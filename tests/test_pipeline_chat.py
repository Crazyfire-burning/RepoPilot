"""Import pipeline, pre-generated explanations, and project chat."""

from __future__ import annotations

from types import SimpleNamespace

from repo_pilot.services.project_chat_service import ProjectChatService


class FakeChatLLM:
    available = True
    model = "fake-chat"

    def __init__(self):
        self.messages = []

    def chat(self, messages, **kwargs):
        self.messages.append(messages)
        return SimpleNamespace(content="根据当前源码，calculate_total 接收 items 并返回总价。")


def _calculate_id(services, project_id: str) -> str:
    functions = services["graph"].get_functions(project_id)
    return next(item["id"] for item in functions if item["name"] == "calculate_total")


def test_pipeline_repairs_bug_and_saves_group_chat_files(services, import_demo):
    metadata = import_demo("python_inventory_bug", "流水线修复")
    project_id = metadata["project_id"]
    state = services["pipeline"].run(project_id, auto_repair=True)
    assert state["status"] == "repaired"
    assert state["required_repair"] is True
    assert state["initial_analysis_failed"] is True
    assert state["analysis_passed"] is True
    assert state["further_analysis_complete"] is True
    assert state["last_verified_run_id"]
    roles = [item["role"] for item in state["messages"]]
    assert roles[:4] == ["CodeAgent", "RepairAgent", "System", "TestAgent"]
    assert roles[-1] == "CodeAgent"
    first = state["messages"][0]
    assert "初步解析" in first["title"]
    assert "测试/检查 未通过" in first["text"]
    files = {
        attachment["name"]: attachment["path"]
        for message in state["messages"]
        for attachment in message.get("attachments") or []
    }
    assert {"preliminary_report.md", "test_results.json", "patch.diff", "validation_report.json"} <= set(files)
    artifact = services["pipeline"].load_artifact(project_id, files["preliminary_report.md"])
    assert "测试 / 检查结果" in artifact["content"]
    working_file = services["manager"].get_working_dir(project_id) / "inventory" / "service.py"
    source_file = services["manager"].get_source_dir(project_id) / "inventory" / "service.py"
    assert "range(len(items) + 1)" not in working_file.read_text(encoding="utf-8")
    assert "range(len(items) + 1)" in source_file.read_text(encoding="utf-8")


def test_pipeline_passes_project_without_repair(services, import_demo):
    metadata = import_demo("python_task_manager", "流水线通过")
    project_id = metadata["project_id"]
    state = services["pipeline"].run(project_id, auto_repair=True)
    assert state["status"] == "passed"
    assert state["required_repair"] is False
    assert state["initial_analysis_failed"] is False
    assert state["further_analysis_complete"] is True
    roles = [item["role"] for item in state["messages"]]
    assert "RepairAgent" not in roles
    assert "TestAgent" not in roles
    assert roles.count("CodeAgent") >= 2


def test_explanations_are_pregenerated_with_source_facts(services, import_demo):
    metadata = import_demo("python_inventory_bug", "说明预生成")
    project_id = metadata["project_id"]
    warm = services["explanation"].prewarm(project_id)
    assert warm["node_count"] > 0
    assert warm["flow_count"] >= 1
    calculate_id = _calculate_id(services, project_id)
    node_result = services["explanation"].node_explanation(project_id, calculate_id)
    assert node_result["cached"] is True
    assert "calculate_total" in node_result["text"]
    for heading in (
        "**作用**",
        "**输入**",
        "**输出**",
        "**处理**",
        "**直接调用**",
        "**外部/未解析调用**",
        "**调用者**",
        "**位置**",
    ):
        assert heading in node_result["text"]
    assert "\n- " in node_result["text"]
    assert "输入" in node_result["text"] and "`items`" in node_result["text"]
    assert "输出" in node_result["text"] and "round(total, 2)" in node_result["text"]
    file_result = services["explanation"].node_explanation(
        project_id, "file:inventory/service.py"
    )
    assert "**作用**" in file_result["text"]
    for heading in (
        "**定义的函数或类**",
        "**导入**",
        "**入口 / 测试候选**",
        "**被导入**",
    ):
        assert heading in file_result["text"]
    assert "calculate_total" in file_result["text"]
    flow = services["graph"].get_execution_flows(project_id)[0]
    flow_result = services["explanation"].flow_explanation(project_id, flow.flow_id)
    assert "**功能**" in flow_result["text"]
    for heading in ("**入口**", "**静态可达函数**", "**调用关系**", "**注意**"):
        assert heading in flow_result["text"]
    assert "main" in flow_result["text"]
    assert services["explanation"]._cache_path(project_id).exists()


def test_llm_refinement_keeps_the_structured_section_layout(services, import_demo):
    from repo_pilot.services.explanation_service import ExplanationService

    metadata = import_demo("python_inventory_bug", "说明LLM")
    project_id = metadata["project_id"]
    calculate_id = _calculate_id(services, project_id)
    explanation = ExplanationService(
        services["settings"],
        manager=services["manager"],
        graph_service=services["graph"],
        llm=FakeChatLLM(),
    )
    result = explanation.node_explanation(
        project_id,
        calculate_id,
        use_llm=True,
        refresh=True,
    )
    assert result["mode"] == "llm"
    assert "根据当前源码" in result["text"]
    for heading in (
        "**作用**",
        "**输入**",
        "**输出**",
        "**处理**",
        "**直接调用**",
        "**外部/未解析调用**",
        "**调用者**",
        "**位置**",
    ):
        assert heading in result["text"]


def test_project_chat_answers_with_concrete_inputs_and_saves_history(services, import_demo):
    metadata = import_demo("python_inventory_bug", "问答")
    project_id = metadata["project_id"]
    node_id = _calculate_id(services, project_id)
    result = services["chat"].ask(
        project_id,
        "calculate_total 的输入和输出是什么？",
        selected_node_id=node_id,
    )
    answer = result["answer"]
    assert result["mode"] == "offline"
    assert "calculate_total" in answer
    assert "`items`" in answer
    assert "round(total, 2)" in answer
    assert "信息不足" not in answer
    assert "没有直接命中索引" not in answer
    assert "README 摘要" not in answer
    history = services["chat"].load_history(project_id)
    assert [item["role"] for item in history[-2:]] == ["user", "assistant"]
    assert services["chat"].history_path(project_id).exists()


def test_project_chat_llm_receives_node_context(services, import_demo):
    metadata = import_demo("python_inventory_bug", "问答上下文")
    project_id = metadata["project_id"]
    node_id = _calculate_id(services, project_id)
    fake = FakeChatLLM()
    chat = ProjectChatService(
        services["settings"],
        manager=services["manager"],
        project_service=services["project"],
        graph_service=services["graph"],
        explanation_service=services["explanation"],
        llm=fake,
    )
    result = chat.ask(
        project_id,
        "calculate_total 的输入和输出是什么？",
        selected_node_id=node_id,
    )
    assert result["mode"] == "llm"
    assert fake.messages
    final_message = fake.messages[0][-1]["content"]
    assert "calculate_total" in final_message
    assert "输入" in final_message
    assert "items" in final_message
