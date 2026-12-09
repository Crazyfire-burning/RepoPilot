"""Agent 单元测试：离线规则与 LLM 工具循环（使用假客户端，不访问网络）。"""

from __future__ import annotations

import json

from repo_pilot.agents.code_agent import CodeAgent
from repo_pilot.agents.fix_rules import apply_rules
from repo_pilot.agents.llm import LLMClient, LLMResponse, ToolCall
from repo_pilot.agents.repair_agent import RepairAgent
from repo_pilot.indexing.index_builder import load_index
from repo_pilot.schemas.issue import CodeIssue, Evidence
from repo_pilot.tools.registry import ToolContext


class FakeLLM(LLMClient):
    available = True
    model = "fake-llm"

    def __init__(self, responses: list[LLMResponse]):
        self.responses = list(responses)

    def chat(self, messages, **kwargs):  # noqa: ANN001
        if not self.responses:
            return LLMResponse(content="（无更多响应）")
        return self.responses.pop(0)


def _context(services, project_id: str, run_id: str | None = None) -> ToolContext:
    manager = services["manager"]
    run_dir = None
    if run_id:
        run_dir = manager.create_run_dir(project_id, run_id)
    return ToolContext(
        project_id=project_id,
        project_root=manager.get_project_root(project_id),
        working=manager.working_access(project_id),
        source=manager.source_access(project_id),
        bundle=load_index(project_id, services["settings"]),
        settings=services["settings"],
        manager=manager,
        run_id=run_id,
        run_dir=run_dir,
        approval_service=services["approval"],
    )


def test_mutable_default_keeps_docstring():
    text = '''def add_item(cart=[], name=None):
    """把商品加入购物车。"""
    cart.append(name)
    return cart
'''
    match = apply_rules(text, "python")
    assert match is not None
    assert match.rule_id == "py-mutable-default"
    lines = match.new_content.splitlines()
    assert lines[0].startswith("def add_item(cart=None")
    assert lines[1].strip() == '"""把商品加入购物车。"""'
    assert lines[2].strip() == "if cart is None:"
    compile(match.new_content, "<test>", "exec")


def test_off_by_one_rule():
    text = "for i in range(len(items) + 1):\n    total += items[i].price\n"
    match = apply_rules(text, "python")
    assert match is not None and match.rule_id == "py-off-by-one-range"
    assert "range(len(items))" in match.new_content


def test_code_agent_llm_tool_loop(services, import_fixture):
    metadata = import_fixture("python_demo")
    context = _context(services, metadata["project_id"])
    fake = FakeLLM(
        [
            LLMResponse(
                content="",
                tool_calls=[ToolCall(call_id="c1", name="find_symbol", arguments={"symbol_name": "UserService"})],
            ),
            LLMResponse(content="# 报告\n`UserService` 定义在 `services/user_service.py`。"),
        ]
    )
    agent = CodeAgent(services["settings"], fake)
    output = agent.run(context, "UserService 在哪里定义？", "understand")
    assert output.mode == "llm"
    assert "services/user_service.py" in output.answer
    assert any(item["tool"] == "find_symbol" for item in output.tool_trace)
    assert any(item.kind == "symbol" for item in output.evidence)


def test_code_agent_llm_issue_json(services, import_fixture):
    metadata = import_fixture("python_demo")
    context = _context(services, metadata["project_id"])
    payload = {
        "title": "登录逻辑疑似有问题",
        "summary": "需要检查密码比较",
        "severity": "high",
        "related_files": ["services/user_service.py"],
        "root_cause_hypothesis": "密码比较逻辑可能不匹配",
        "confidence": 0.7,
    }
    fake = FakeLLM([LLMResponse(content=json.dumps(payload, ensure_ascii=False))])
    agent = CodeAgent(services["settings"], fake)
    output = agent.run(context, "登录失败", "bug_fix")
    assert output.issue is not None
    assert output.issue.severity == "high"
    assert output.issue.related_files == ["services/user_service.py"]
    assert output.issue.confidence == 0.7


def test_repair_agent_llm_patch(services, import_demo):
    metadata = import_demo("python_inventory_bug", "llm-repair")
    project_id = metadata["project_id"]
    context = _context(services, project_id, "run-llmrepair1")
    original = context.working.read_text("inventory/service.py")
    fixed = original.replace("range(len(items) + 1)", "range(len(items))")
    payload = {
        "root_cause": "循环多访问一个位置",
        "approach": "修正 range 边界",
        "edits": [
            {
                "path": "inventory/service.py",
                "new_content": fixed,
                "explanation": "移除 +1",
            }
        ],
        "risks": ["边界语义"],
        "test_plan": ["运行 pytest"],
        "confidence": 0.85,
    }
    fake = FakeLLM([LLMResponse(content=json.dumps(payload, ensure_ascii=False))])
    issue = CodeIssue(
        issue_id="issue-llm",
        title="越界",
        related_files=["inventory/service.py"],
        confidence=0.6,
    )
    output = RepairAgent(services["settings"], fake).run(
        context, issue, [Evidence(evidence_id="e1", kind="file", path="inventory/service.py")]
    )
    assert output.plan is not None
    assert output.plan.metadata["mode"] == "llm"
    assert "range(len(items))" in output.plan.diff
    assert context.working.read_text("inventory/service.py") == original, "生成 Patch 阶段不得修改文件"
