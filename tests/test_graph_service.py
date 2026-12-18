"""图谱服务：架构、调用、数据流、详情与搜索。"""

from __future__ import annotations

from repo_pilot.services.graph_service import GraphService


def test_architecture_graph_has_evidence_and_internal_imports(services, import_demo):
    metadata = import_demo("python_inventory_bug", "图谱项目")
    graph = GraphService(services["settings"], services["manager"]).get_architecture_graph(metadata["project_id"])
    assert any(node.kind == "project" for node in graph.nodes)
    assert any(node.kind == "directory" for node in graph.nodes)
    assert any(node.kind == "file" and node.file_path == "main.py" for node in graph.nodes)
    imports = [edge for edge in graph.edges if edge.relation == "imports"]
    assert imports
    assert all(edge.file_path and edge.line for edge in imports)
    assert all(edge.source in graph.node_map and edge.target in graph.node_map for edge in imports)


def test_call_graph_resolves_main_to_report_and_service(services, import_demo):
    metadata = import_demo("python_inventory_bug", "调用图项目")
    graph_service = GraphService(services["settings"], services["manager"])
    project_id = metadata["project_id"]
    functions = graph_service.get_functions(project_id)
    main = next(item for item in functions if item["name"] == "main")
    graph = graph_service.get_call_graph(project_id, main["id"], depth=2)
    labels = {node.label for node in graph.nodes}
    assert {"main", "format_receipt", "summarize"} <= labels
    assert any(edge.relation == "calls" for edge in graph.edges)
    assert all(edge.line and edge.file_path for edge in graph.edges)


def test_dataflow_graph_returns_parameters_and_return_fact(services, import_demo):
    metadata = import_demo("python_inventory_bug", "数据流项目")
    graph_service = GraphService(services["settings"], services["manager"])
    project_id = metadata["project_id"]
    calculate = next(item for item in graph_service.get_functions(project_id) if item["name"] == "calculate_total")
    graph = graph_service.get_dataflow_graph(project_id, calculate["id"])
    labels = {node.label for node in graph.nodes}
    assert "items" in labels
    assert any(node.kind == "return" for node in graph.nodes)
    assert any(edge.relation in {"depends_on", "returns_local", "passes_argument"} for edge in graph.edges)


def test_node_detail_and_search(services, import_demo):
    metadata = import_demo("python_inventory_bug", "详情项目")
    graph_service = GraphService(services["settings"], services["manager"])
    project_id = metadata["project_id"]
    file_node = next(node for node in graph_service.get_architecture_graph(project_id).nodes if node.file_path == "main.py")
    detail = graph_service.get_node_detail(project_id, file_node.id)
    assert detail is not None
    assert detail.file_path == "main.py"
    results = graph_service.search_nodes(project_id, "calculate")
    assert any("calculate" in item["label"] for item in results)


def test_bug_workflow_runs_review_before_approval(services, import_demo):
    metadata = import_demo("python_inventory_bug", "审查项目")
    result = services["task"].start_run(metadata["project_id"], "修复 calculate_total 的 IndexError", "bug_fix")
    assert result["awaiting_approval"]
    review = result["state"]["review_result"]
    assert review["decision"] == "approved"
    assert review["semantic_review"] is False
    assert review["mode"] == "rule_review"
    run_dir = services["manager"].get_run_dir(metadata["project_id"], result["task"]["run_id"])
    assert (run_dir / "review_result.json").exists()


def test_graph_cache_is_invalidated_by_reindex(services, import_demo):
    metadata = import_demo("python_inventory_bug", "缓存项目")
    project_id = metadata["project_id"]
    graph_service = GraphService(services["settings"], services["manager"])
    first = graph_service.get_architecture_graph(project_id)
    services["project"].reindex(project_id)
    second = graph_service.get_architecture_graph(project_id)
    assert first is not second
    assert second.project_id == project_id
    assert second.nodes and second.edges


def test_execution_flow_uses_main_guard_not_first_function(services, import_demo):
    metadata = import_demo("python_inventory_bug", "入口流程")
    graph_service = GraphService(services["settings"], services["manager"])
    flows = graph_service.get_execution_flows(metadata["project_id"])
    assert flows
    main_flow = next(flow for flow in flows if "main()" in flow.label)
    assert main_flow.resolution == "resolved"
    assert main_flow.entry_symbol_id
    graph = graph_service.get_call_graph_for_flow(metadata["project_id"], main_flow.flow_id, depth=3)
    labels = {node.label for node in graph.nodes}
    assert "main" in labels
    assert "Product.subtotal" in labels


def test_architecture_tree_uses_contains_not_imports(services, import_demo):
    metadata = import_demo("python_inventory_bug", "树布局")
    graph_service = GraphService(services["settings"], services["manager"])
    graph = graph_service.get_architecture_graph(metadata["project_id"], depth=2)
    from repo_pilot.visualization.plotly_graph import _architecture_positions
    positions = _architecture_positions(graph)
    assert graph.focus_id == f"project:{metadata['project_id']}"
    assert positions[graph.focus_id][0] == 0
    for edge in graph.edges:
        if edge.relation == "contains":
            assert edge.source in positions and edge.target in positions
    filtered = graph.model_copy(update={"edges": [edge for edge in graph.edges if edge.relation != "imports"]})
    assert _architecture_positions(filtered) == positions
    by_id = {node.id: node for node in graph.nodes}
    for edge in graph.edges:
        if edge.relation == "contains":
            assert positions[edge.target][0] > positions[edge.source][0]
            assert by_id[edge.source].kind in {"project", "directory"}


def test_invalid_focus_does_not_fallback_to_another_function(services, import_demo):
    metadata = import_demo("python_inventory_bug", "无效焦点")
    graph_service = GraphService(services["settings"], services["manager"])
    graph = graph_service.get_call_graph(metadata["project_id"], "symbol:missing", "callees", 2)
    assert graph.nodes == []
    assert any("未回退" in warning or "不存在" in warning for warning in graph.warnings)


def test_function_architecture_graph_uses_file_root_and_function_leaves(services, import_demo):
    metadata = import_demo("python_task_manager", "函数架构")
    project_id = metadata["project_id"]
    graph = services["graph"].get_function_architecture_graph(
        project_id, "taskmanager/models.py"
    )
    assert graph.view == "architecture"
    assert graph.nodes[0].kind == "file"
    assert graph.nodes[0].file_path == "taskmanager/models.py"
    classes = [node for node in graph.nodes if node.kind == "class"]
    methods = [node for node in graph.nodes if node.kind == "method"]
    assert any(node.label.endswith("Task") for node in classes)
    assert {node.label for node in methods} >= {"Task.complete", "Task.to_dict"}
    assert all(
        edge.relation == "contains" and edge.source in graph.node_map and edge.target in graph.node_map
        for edge in graph.edges
    )
    assert any(
        node.kind == "method"
        and node.parent_id
        and graph.node_map[node.parent_id].kind == "class"
        for node in graph.nodes
    )


def test_architecture_figure_is_undirected(services, import_demo):
    from repo_pilot.visualization.plotly_graph import build_graph_figure

    metadata = import_demo("python_inventory_bug", "无向架构")
    graph = services["graph"].get_architecture_graph(metadata["project_id"])
    figure = build_graph_figure(graph)
    assert not any(bool(annotation.showarrow) for annotation in figure.layout.annotations)


def test_call_graph_function_nodes_have_identity_colors(services, import_demo):
    from repo_pilot.visualization.plotly_graph import build_graph_figure

    metadata = import_demo("python_inventory_bug", "节点颜色")
    project_id = metadata["project_id"]
    flow = next(
        item
        for item in services["graph"].get_execution_flows(project_id)
        if "main()" in item.label
    )
    graph = services["graph"].get_call_graph_for_flow(project_id, flow.flow_id, depth=3)
    figure = build_graph_figure(graph)
    function_trace = next(
        trace for trace in figure.data if trace.name == "函数 / 类（颜色区分节点）"
    )
    colors = list(function_trace.marker.color)
    assert len(colors) >= 3
    assert len(set(colors)) == len(colors)
    assert any(bool(annotation.showarrow) for annotation in figure.layout.annotations)
