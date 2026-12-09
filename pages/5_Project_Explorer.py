"""项目探索：架构图、Python 调用图与函数级数据流。"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from repo_pilot.ui_helpers import (  # noqa: E402
    error_block,
    get_services,
    hero,
    inject_css,
    project_selector,
    sidebar_nav,
)
from repo_pilot.visualization.plotly_graph import build_graph_figure  # noqa: E402

st.set_page_config(page_title="项目探索 / RepoPilot", page_icon="◫", layout="wide")
inject_css()
sidebar_nav("explorer")
st.markdown(
    """
    <style>
    body:has(.page-explorer) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Project_Explorer"] {
        color: #FFFFFF !important; border-left-color: #C9A45C !important; background: transparent !important;
    }
    body:has(.page-explorer) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Project_Explorer"] span {
        color: #FFFFFF !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
hero("项目探索", "从项目结构进入模块、文件和函数；调用与数据流分开呈现，所有关系都可回到源码。")

services = get_services()
graph_service = services["graph"]
explain_service = services["graph_explain"]
project_id = project_selector(key="explore_project", sidebar=False)
if not project_id:
    st.info("请先在「项目管理」导入一个仓库。")
    st.stop()

view = st.radio("视图", ["架构视图", "调用视图", "数据流视图"], horizontal=True, key="graph_view")
functions = graph_service.get_functions(project_id)
function_labels = {f"{item['label']} · {item['file_path']}:{item['start_line']}": item["id"] for item in functions}
default_function = next((label for label in function_labels if "main" in label), next(iter(function_labels), None))

if view == "架构视图":
    depth = st.selectbox("展开层级", [1, 2], index=1, format_func=lambda value: "项目 / 一级目录" if value == 1 else "目录 / 文件")
    graph = graph_service.get_architecture_graph(project_id, depth=depth)
    focus_id = None
elif view == "调用视图":
    cols = st.columns([2, 1, 1])
    focus_label = cols[0].selectbox("聚焦函数", list(function_labels), index=list(function_labels).index(default_function) if default_function else 0) if function_labels else None
    direction_label = cols[1].selectbox("方向", ["上下游", "只看被调用", "只看调用者"])
    depth = cols[2].selectbox("深度", [1, 2], index=0)
    focus_id = function_labels.get(focus_label) if focus_label else None
    graph = graph_service.get_call_graph(project_id, focus_id, {"上下游": "both", "只看被调用": "callees", "只看调用者": "callers"}[direction_label], depth=depth)
else:
    if not function_labels:
        st.info("当前项目没有可展示的 Python 函数。")
        st.stop()
    cols = st.columns([2, 1])
    focus_label = cols[0].selectbox("函数范围", list(function_labels), index=list(function_labels).index(default_function) if default_function else 0)
    focus_id = function_labels[focus_label]
    base_graph = graph_service.get_dataflow_graph(project_id, focus_id)
    variable_names = sorted({node.label for node in base_graph.nodes if node.kind in {"parameter", "variable", "return"}})
    variable = cols[1].selectbox("变量过滤", ["全部变量"] + variable_names)
    graph = graph_service.get_dataflow_graph(project_id, focus_id, None if variable == "全部变量" else variable)

left, center, right = st.columns([0.75, 2.2, 1.15], gap="large")
with left:
    st.markdown("### 探索")
    query = st.text_input("搜索节点", placeholder="函数、文件或目录名")
    if query:
        results = graph_service.search_nodes(project_id, query)
        if results:
            labels = {f"{item['label']} · {item['kind']}": item["id"] for item in results}
            picked = st.selectbox("搜索结果", list(labels), key="graph_search_result")
            if st.button("聚焦所选节点", use_container_width=True):
                st.session_state["selected_node_id"] = labels[picked]
                st.rerun()
        else:
            st.caption("没有匹配节点。")
    quick_nodes = {
        f"{node.kind} · {node.label} · {node.file_path or ''}": node.id
        for node in graph.nodes
        if node.kind in {"project", "directory", "file", "function", "method"}
    }
    if quick_nodes:
        picked_node = st.selectbox("快速定位节点", list(quick_nodes), key=f"quick-node-{view}")
        if st.button("查看所选节点", use_container_width=True):
            st.session_state["selected_node_id"] = quick_nodes[picked_node]
            st.rerun()
    st.markdown("### 图例")
    st.caption("节点：项目 / 目录 / 文件 / 函数 / 方法 / 参数 / 变量 / 返回")
    st.caption("关系：contains、imports、calls、passes_argument、returns、defines、uses、depends_on")
    st.caption("无法解析的调用不会画成确定边。")
    if graph.warnings:
        st.markdown("### 解析提示")
        for warning in graph.warnings[:5]:
            st.caption(warning)

with center:
    st.markdown(f"### {view} · {len(graph.nodes)} 个节点 / {len(graph.edges)} 条边")
    figure = build_graph_figure(graph, st.session_state.get("selected_node_id"))
    selected_id = None
    try:
        event = st.plotly_chart(
            figure,
            use_container_width=True,
            on_select="rerun",
            selection_mode="points",
            key=f"graph-chart-{view}-{focus_id or 'architecture'}",
        )
        points = getattr(getattr(event, "selection", None), "points", None) or []
        if points:
            custom = points[0].get("customdata")
            selected_id = custom[0] if isinstance(custom, list) else custom
    except TypeError:
        st.plotly_chart(figure, use_container_width=True, key=f"graph-chart-{view}-{focus_id or 'architecture'}")
    if selected_id:
        st.session_state["selected_node_id"] = selected_id

    if graph.edges:
        edge_labels = {f"{edge.relation} · {edge.file_path}:{edge.line}": edge.id for edge in graph.edges[:80]}
        edge_pick = st.selectbox("查看关系证据", ["选择一个关系"] + list(edge_labels), key="graph_edge_pick")
        if edge_pick != "选择一个关系":
            edge_id = edge_labels[edge_pick]
            edge = next((item for item in graph.edges if item.id == edge_id), None)
            if edge:
                st.markdown(f"**{edge.relation}** · `{edge.file_path}:{edge.line}` · {edge.resolution}")
                if edge.evidence:
                    st.code(edge.evidence, language="text")
                st.caption("静态分析结果，不代表运行时轨迹。")

with right:
    st.markdown("### 节点详情")
    selected_node_id = st.session_state.get("selected_node_id")
    if not selected_node_id:
        st.caption("在图中点击节点，或使用左侧搜索。")
    else:
        detail = graph_service.get_node_detail(project_id, selected_node_id)
        if detail is None:
            st.caption("节点详情不可用。")
        else:
            st.markdown(f"#### {detail.label}")
            st.caption(f"{detail.kind} · `{detail.file_path or '—'}`:{detail.start_line or '—'}-{detail.end_line or '—'}")
            if detail.signature:
                st.code(detail.signature, language="text")
            if detail.docstring:
                st.markdown(detail.docstring[:1200])
            if detail.source:
                with st.expander("源码片段", expanded=False):
                    st.code(detail.source, language="python" if detail.language == "python" else "text")
            if detail.callers:
                st.markdown("**调用者**")
                for item in detail.callers[:6]:
                    st.caption(f"{item['label']} · 第 {item['line']} 行")
            if detail.callees:
                st.markdown("**被调用**")
                for item in detail.callees[:6]:
                    st.caption(f"{item['label']} · 第 {item['line']} 行")
            if st.button("AI 解释当前节点", use_container_width=True):
                with st.spinner("基于当前节点与真实源码生成解释..."):
                    try:
                        explanation = explain_service.explain_node(detail.model_dump())
                        st.session_state["graph_explanation"] = explanation
                    except Exception as exc:
                        error_block(exc, "解释失败")
            if st.session_state.get("graph_explanation"):
                st.markdown("#### 解释")
                st.markdown(st.session_state["graph_explanation"])
            if not explain_service.available:
                st.caption("当前为离线模式：显示模板摘要，不会伪装成 LLM 语义解释。")

st.caption("图谱为静态代码关系；调用图只展示可保守解析的 Python 调用，数据流不代表运行时具体值。")
