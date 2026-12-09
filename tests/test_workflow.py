"""端到端工作流：理解、诊断、审批、应用、测试与重试上限。"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from repo_pilot.agents.fix_rules import RuleMatch
from repo_pilot.agents.supervisor import Supervisor


def test_supervisor_classification():
    supervisor = Supervisor()
    assert supervisor.classify("登录失败，请修复") == "bug_fix"
    assert supervisor.classify("解释这个项目的模块结构") == "understand"
    assert supervisor.classify("查看订单创建流程") == "understand"
    assert supervisor.classify("随便看看", "bug_fix") == "bug_fix"


def test_understand_workflow(services, import_demo):
    metadata = import_demo("python_task_manager", "任务管理器")
    project_id = metadata["project_id"]
    result = services["task"].start_run(
        project_id, "这个项目由哪些模块构成？入口在哪里？", "understand"
    )
    assert not result["awaiting_approval"]
    assert not result["error"]
    task = result["task"]
    assert task["status"] == "completed"
    state = result["state"]
    assert state["final_report"]["outcome"] == "understood"
    assert "模块" in state["answer"]
    assert state["evidence"]
    run_dir = services["manager"].get_run_dir(project_id, task["run_id"])
    assert (run_dir / "final_report.md").exists()
    assert (run_dir / "events.jsonl").exists()


def test_bug_approve_and_validate(services, import_demo):
    metadata = import_demo("python_inventory_bug", "库存Bug")
    project_id = metadata["project_id"]
    working_file = services["manager"].get_working_dir(project_id) / "inventory" / "service.py"
    source_file = services["manager"].get_source_dir(project_id) / "inventory" / "service.py"
    original = working_file.read_text(encoding="utf-8")

    result = services["task"].start_run(
        project_id,
        "库存结算出现 IndexError：calculate_total 计算总价值时多遍历了一次，请定位原因并修复。",
        "bug_fix",
    )
    assert result["awaiting_approval"], result
    assert result["task"]["status"] == "awaiting_approval"
    assert working_file.read_text(encoding="utf-8") == original, "审批前不得修改工作副本"
    plan = result["state"]["repair_plan"]
    assert plan and plan["rule_id"] == "py-off-by-one-range"
    assert "range(len(items) + 1)" in plan["diff"]

    resumed = services["task"].resume_run(
        project_id, result["task"]["run_id"], "approve", "确认修复"
    )
    assert not resumed["awaiting_approval"]
    state = resumed["state"]
    assert state["final_report"]["outcome"] == "verified", state.get("final_report")
    validation = state["validation_reports"][-1]
    assert validation["status"] == "passed"
    assert "range(len(items))" in working_file.read_text(encoding="utf-8")
    assert "range(len(items) + 1)" in source_file.read_text(encoding="utf-8")
    assert (services["manager"].get_run_dir(project_id, resumed["task"]["run_id"]) / "application.json").exists()


def test_bug_reject_keeps_files(services, import_demo):
    metadata = import_demo("python_inventory_bug", "库存Bug拒绝")
    project_id = metadata["project_id"]
    working_file = services["manager"].get_working_dir(project_id) / "inventory" / "service.py"
    original = working_file.read_text(encoding="utf-8")

    result = services["task"].start_run(project_id, "结算时 IndexError，请修复 calculate_total", "bug_fix")
    assert result["awaiting_approval"]
    resumed = services["task"].resume_run(
        project_id, result["task"]["run_id"], "reject", "不同意修改"
    )
    assert resumed["task"]["status"] == "rejected"
    assert resumed["state"]["final_report"]["outcome"] == "rejected"
    assert working_file.read_text(encoding="utf-8") == original


def test_retry_limit_with_bad_patch(
    services, import_demo, isolated_workspace, monkeypatch
):
    """故意错误的 Patch 会被 TestAgent 发现，并在轮次上限后安全结束。"""
    monkeypatch.setenv("REPOPILOT_MAX_REPAIR_ROUNDS", "1")
    from repo_pilot.config import get_settings, reset_settings
    from repo_pilot.services.task_service import TaskService
    from repo_pilot.workspace.manager import WorkspaceManager

    reset_settings()
    settings = get_settings()
    manager = WorkspaceManager(settings)
    task_service = TaskService(settings, manager)

    metadata = import_demo("python_inventory_bug", "库存Bug错误修复")
    project_id = metadata["project_id"]

    def bad_rule(text: str):
        match = re.search(r"range\(len\(items\) \+ 1\)", text)
        if not match:
            return None
        new_text = text[: match.start()] + "range(len(items) + 2)" + text[match.end() :]
        return RuleMatch(
            rule_id="test-bad-rule",
            description="测试用错误修复",
            new_content=new_text,
            line=text[: match.start()].count("\n") + 1,
            risk="故意引入错误",
            evidence=match.group(0),
        )

    import repo_pilot.agents.fix_rules as fix_rules

    monkeypatch.setattr(fix_rules, "RULES", [("test-bad-rule", {"python"}, bad_rule)])
    original = (manager.get_working_dir(project_id) / "inventory" / "service.py").read_text(
        encoding="utf-8"
    )

    result = task_service.start_run(project_id, "修复 calculate_total 越界问题", "bug_fix")
    assert result["awaiting_approval"]
    resumed = task_service.resume_run(project_id, result["task"]["run_id"], "approve", "测试错误补丁")
    state = resumed["state"]
    assert state["validation_reports"][-1]["status"] == "failed"
    assert state["final_report"]["outcome"] == "validation_failed"
    assert state["retry_count"] == 1
    assert resumed["task"]["status"] == "failed"
    # Patch 已应用，但测试失败；文件仍可被重置
    assert "range(len(items) + 2)" in (
        manager.get_working_dir(project_id) / "inventory" / "service.py"
    ).read_text(encoding="utf-8")
    manager.reset_working_copy(project_id)
    assert (manager.get_working_dir(project_id) / "inventory" / "service.py").read_text(
        encoding="utf-8"
    ) == original
