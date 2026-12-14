"""项目探索：架构图、Python 调用图与函数级数据流。"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from repo_pilot.ui_helpers import (  # noqa: E402
    _PANEL_ICON,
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
    [class*="st-key-node-detail-panel"] {
        position: fixed !important; top: 0; right: 0; width: min(450px, 44vw);
        height: 100vh; overflow-y: auto; overflow-x: hidden; z-index: 9999; direction: ltr;
        background: #F6F7F1; border-left: 1px solid #1B211D; border-radius: 0;
        padding: .65rem 1rem 1rem; box-shadow: -8px 0 28px rgba(27,33,29,.18);
        scrollbar-gutter: stable;
    }
    .rp-panel-grip { position: fixed; width: 6px; z-index: 10002; cursor: ew-resize; background: transparent; }
    .rp-panel-grip:hover { background: #C9A45C; }
    [class*="st-key-node-detail-panel"] .stButton button { min-height: 1.8rem; font-size: .78rem; }
    [class*="st-key-node-detail-header"] { position: sticky !important; top: 0; z-index: 30; background: #F6F7F1; padding: .1rem 0 .25rem; margin: 0 0 .3rem; border-bottom: 1px solid #D7DDD3; }
    [class*="st-key-node-detail-header"] [data-testid="stVerticalBlock"] { gap: .02rem !important; }
    [class*="st-key-node-detail-header"] h4 { font-size: 1rem; line-height: 1.15; margin: 0 0 .08rem; }
    [class*="st-key-node-detail-header"] [data-testid="stCaptionContainer"] { margin: 0 !important; padding: 0 !important; line-height: 1.25 !important; font-size: .68rem !important; }
    [class*="st-key-node-detail-header"] [data-testid="stCaptionContainer"] p { margin: 0 !important; line-height: 1.25 !important; }
    [class*="st-key-close-node-detail"] button { width: 1.9rem !important; height: 1.9rem !important; min-height: 1.9rem !important; padding: 0 !important; border-radius: 999px !important; background: #F6F7F1 !important; color: #1B211D !important; border: 1px solid #AEB8A9 !important; box-shadow: none !important; }
    [class*="st-key-node-detail-panel"] p { max-width: none; }
    .rp-detail-fixed { position: fixed; top: .3rem; right: .35rem; z-index: 10000; background: #F6F7F1; color: #1B211D; border-color: var(--rule-strong); }
    .rp-panel-close { width: 1.9rem; height: 1.9rem; background: #F6F7F1; color: #1B211D; border-color: var(--rule-strong); }
    [class*="st-key-detail_toggle"], [class*="st-key-close-node-detail"] { display: none !important; }
    [class*="st-key-detail_toggle"] { position: fixed !important; top: .25rem !important; right: .35rem !important; z-index: 10000 !important; width: auto !important; }
    [class*="st-key-detail_toggle"] button { width: 2.15rem !important; height: 2.15rem !important; min-height: 2.15rem !important; padding: 0 !important; border-radius: 999px !important; background: #F6F7F1 !important; color: #1B211D !important; border: 1px solid #AEB8A9 !important; font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif !important; font-size: .8rem !important; box-shadow: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)
hero("项目探索", "")

services = get_services()
graph_service = services["graph"]
explain_service = services["graph_explain"]
project_id = project_selector(key="explore_project", sidebar=False)
if not project_id:
    st.info("请先在「项目管理」导入一个仓库。")
    st.stop()

# 视图与展开层级同一行，节省首屏高度。
top = st.columns([2.1, 1, 1], gap="large")
with top[0]:
    view = st.radio("视图", ["架构视图", "调用视图", "数据流视图"], horizontal=True, key="graph_view", label_visibility="collapsed")
with top[1]:
    if view == "调用视图":
        depth_label = st.selectbox("展开深度", ["1 层", "2 层", "3 层", "全部"], index=3, label_visibility="collapsed")
        depth = None if depth_label == "全部" else int(depth_label.split()[0])
    else:
        depth = st.selectbox("展开层级", [1, 2], index=0, format_func=lambda value: "项目 / 一级目录" if value == 1 else "目录 / 文件", label_visibility="collapsed")
with top[2]:
    show_imports = st.checkbox("显示文件依赖", value=False) if view == "架构视图" else False

index_token = graph_service.get_index_token(project_id)
state_prefix = f"explorer:{project_id}:{view}:{index_token}"
selected_node_key = f"{state_prefix}:selected_node_id"
detail_open_key = f"{state_prefix}:detail_open"
explanation_key = f"{state_prefix}:explanation"
edge_pick_key = f"{state_prefix}:edge_pick"
search_result_key = f"{state_prefix}:search_result"
flow_explanation_key = f"{state_prefix}:flow_explanation"
if detail_open_key not in st.session_state:
    st.session_state[detail_open_key] = True
current_flow = None
current_flow_context = {}
functions = graph_service.get_functions(project_id)
function_labels = {f"{item['label']} · {item['file_path']}:{item['start_line']}": item["id"] for item in functions}
default_function = next((label for label in function_labels if "main" in label), next(iter(function_labels), None))
focus_id = None

if view == "架构视图":
    graph = graph_service.get_architecture_graph(project_id, depth=depth)
    if not show_imports:
        graph = graph.model_copy(update={"edges": [edge for edge in graph.edges if edge.relation != "imports"]})
    view_label = "架构视图"
elif view == "调用视图":
    flows = [flow for flow in graph_service.get_execution_flows(project_id) if flow.resolution == "resolved" and flow.entry_symbol_id]
    mode = st.radio("调用探索模式", ["功能执行流程", "指定函数局部关系"], horizontal=True, key="call_mode")
    if mode == "功能执行流程":
        if not flows:
            st.info("暂未识别到可靠执行入口。请切到「指定函数局部关系」手动选择函数。")
            graph = graph_service.get_call_graph(project_id, None, "callees", depth=depth)
            view_label = "调用视图 · 执行流程"
        else:
            flow_labels = {f"{flow.label} · {flow.entry_kind}": flow.flow_id for flow in flows}
            default_flow = next((label for label in flow_labels if "main" in label.lower()), next(iter(flow_labels)))
            selected_flow_label = st.selectbox("执行流程", list(flow_labels), index=list(flow_labels).index(default_flow))
            focus_id = flow_labels[selected_flow_label]
            selected_flow = next(flow for flow in flows if flow.flow_id == focus_id)
            current_flow = selected_flow
            graph = graph_service.get_call_graph_for_flow(project_id, focus_id, depth=depth)
            current_flow_context = graph.model_dump(mode="json")
            current_flow_context["flow"] = selected_flow.model_dump(mode="json")
            view_label = "调用视图 · 执行流程"
    else:
        if not function_labels:
            st.info("当前项目没有可展示的 Python 函数。")
            st.stop()
        controls = st.columns([2.3, 1.7], gap="large")
        focus_label = controls[0].selectbox("聚焦函数", list(function_labels), index=list(function_labels).index(default_function) if default_function else 0)
        focus_id = function_labels[focus_label]
        controls[1].caption("函数局部关系：显示指定函数的直接上下游，不代表完整功能执行流程。")
        graph = graph_service.get_function_neighborhood(project_id, focus_id, "both", depth=depth)
        view_label = "调用视图 · 函数局部关系"
else:
    if not function_labels:
        st.info("当前项目没有可展示的 Python 函数。")
        st.stop()
    controls = st.columns([2, 1], gap="large")
    focus_label = controls[0].selectbox("函数范围", list(function_labels), index=list(function_labels).index(default_function) if default_function else 0)
    focus_id = function_labels[focus_label]
    base_graph = graph_service.get_dataflow_graph(project_id, focus_id)
    variable_names = sorted({node.label for node in base_graph.nodes if node.kind in {"parameter", "variable", "return"}})
    variable = controls[1].selectbox("变量过滤", ["全部变量"] + variable_names)
    graph = graph_service.get_dataflow_graph(project_id, focus_id, None if variable == "全部变量" else variable)
    view_label = "数据流视图"

# 搜索框直接位于视图标题下方；左侧不再占用图谱面积。
st.markdown(f"### {view_label} · {len(graph.nodes)} 个节点 / {len(graph.edges)} 条边")
query = st.text_input("搜索节点", placeholder="函数、文件或目录名", key="graph_search_query", label_visibility="collapsed")
if query:
    results = graph_service.search_nodes(project_id, query)
    if results:
        labels = {f"{item['label']} · {item['kind']}": item["id"] for item in results}
        picked = st.selectbox("搜索结果", list(labels), key=search_result_key)
        if st.button("定位搜索结果", use_container_width=False):
            st.session_state[selected_node_key] = labels[picked]
            st.session_state[detail_open_key] = True
            st.rerun()
    else:
        st.caption("没有匹配节点。")

pre_selected = st.session_state.get(selected_node_key)
ancestor_ids: set[str] = set()
if pre_selected:
    parent_by_child = {edge.target: edge.source for edge in graph.edges if edge.relation == "contains"}
    cursor = pre_selected
    while cursor in parent_by_child and parent_by_child[cursor] not in ancestor_ids:
        cursor = parent_by_child[cursor]
        ancestor_ids.add(cursor)
figure = build_graph_figure(graph, pre_selected, ancestor_ids)
selected_id = None
try:
    event = st.plotly_chart(
        figure,
        use_container_width=True,
        on_select="rerun",
        selection_mode="points",
        config={"scrollZoom": False},
        key=f"graph-chart-{state_prefix}-{focus_id or 'architecture'}",
    )
    points = getattr(getattr(event, "selection", None), "points", None) or []
    if points:
        custom = points[0].get("customdata")
        selected_id = custom[0] if isinstance(custom, list) else custom
except TypeError:
    st.plotly_chart(figure, use_container_width=True, config={"scrollZoom": False}, key=f"graph-chart-{state_prefix}-{focus_id or 'architecture'}")
components.html(
    """
    <script>
    (function(){
      const pdoc = window.parent.document;
      const pwin = window.parent;
      function attach(plot){
        if(plot.dataset.ctrlZoom === "1") return;
        plot.dataset.ctrlZoom = "1";
        plot.addEventListener("wheel", function(ev){
          if(!ev.ctrlKey || !pwin.Plotly) return;
          ev.preventDefault();
          ev.stopPropagation();
          const fl = plot._fullLayout;
          if(!fl) return;
          const xr = fl.xaxis.range.slice(), yr = fl.yaxis.range.slice();
          const rect = plot.getBoundingClientRect();
          const fx = (ev.clientX - rect.left) / rect.width;
          const fy = 1 - (ev.clientY - rect.top) / rect.height;
          const cx = xr[0] + (xr[1] - xr[0]) * fx;
          const cy = yr[0] + (yr[1] - yr[0]) * fy;
          const factor = ev.deltaY > 0 ? 1.18 : 0.84;
          pwin.Plotly.relayout(plot, {
            "xaxis.range": [cx - (cx - xr[0]) * factor, cx + (xr[1] - cx) * factor],
            "yaxis.range": [cy - (cy - yr[0]) * factor, cy + (yr[1] - cy) * factor]
          });
        }, {passive:false});
      }
      function setupPanel(){
        const panel = pdoc.querySelector('[class*="st-key-node-detail-panel"]');
        const oldGrip = pdoc.querySelector('.rp-panel-grip');
        if(!panel){ if(oldGrip) oldGrip.remove(); return; }
        if(!oldGrip){
          const grip = pdoc.createElement('div');
          grip.className = 'rp-panel-grip';
          pdoc.body.appendChild(grip);
          const place = () => { const r = panel.getBoundingClientRect(); grip.style.left = (r.left - 3) + "px"; grip.style.top = r.top + "px"; grip.style.height = r.height + "px"; };
          place();
          grip.addEventListener("pointerdown", function(ev){
            ev.preventDefault();
            const startX = ev.clientX;
            const startWidth = panel.getBoundingClientRect().width;
            const move = function(e){
              const width = Math.min(Math.max(startWidth + (startX - e.clientX), 320), Math.min(900, pwin.innerWidth - 40));
              panel.style.width = width + "px";
              place();
            };
            const up = function(){ pdoc.removeEventListener("pointermove", move); pdoc.removeEventListener("pointerup", up); };
            pdoc.addEventListener("pointermove", move);
            pdoc.addEventListener("pointerup", up);
          });
          new MutationObserver(place).observe(panel, {attributes:true, attributeFilter:["style","class"]});
        }
      }
      function scan(){ pdoc.querySelectorAll(".js-plotly-plot").forEach(attach); setupPanel(); }
      scan();
      new MutationObserver(scan).observe(pdoc.body, {childList:true, subtree:true});
    })();
    </script>
    """,
    height=0,
)

if selected_id:
    previous = st.session_state.get(selected_node_key)
    st.session_state[selected_node_key] = selected_id
    st.session_state[detail_open_key] = True
    if previous != selected_id:
        st.session_state.pop(explanation_key, None)

selected_in_graph = st.session_state.get(selected_node_key)
if selected_in_graph and selected_in_graph not in {node.id for node in graph.nodes}:
    st.session_state.pop(selected_node_key, None)
    st.session_state[detail_open_key] = False

if graph.warnings:
    for warning in graph.warnings[:4]:
        st.caption(f"提示：{warning}")

if graph.edges:
    edge_labels = {f"{edge.relation} · {edge.file_path}:{edge.line}": edge.id for edge in graph.edges[:80]}
    edge_pick = st.selectbox("查看关系证据", ["选择一个关系"] + list(edge_labels), key=edge_pick_key)
    if edge_pick != "选择一个关系":
        edge = next((item for item in graph.edges if item.id == edge_labels[edge_pick]), None)
        if edge:
            st.caption(f"{edge.relation} · `{edge.file_path}:{edge.line}` · {edge.resolution}")
            if edge.evidence:
                st.code(edge.evidence, language="text")

selected_node_id = st.session_state.get(selected_node_key)
if st.session_state.get(detail_open_key, True):
    detail = graph_service.get_node_detail(project_id, selected_node_id) if selected_node_id else None
    with st.container(key="node-detail-panel"):
        with st.container(key="node-detail-header"):
            head = st.columns([1, 12], gap="small")
            head[0].markdown(f'<button class="rp-icon-toggle rp-panel-close" data-target="close-node-detail" title="收起详情" aria-label="收起详情">{_PANEL_ICON}</button>', unsafe_allow_html=True)
            if head[0].button(" ", key="close-node-detail", help="收起详情"):
                st.session_state[detail_open_key] = False
                st.rerun()
            if detail is not None:
                head[1].markdown(f"#### {detail.label}")
                head[1].caption(f"{detail.kind} · `{detail.file_path or '—'}`:{detail.start_line or '—'}-{detail.end_line or '—'}")
                metadata = detail.metadata or {}
                if metadata.get("file_count") is not None:
                    head[1].caption(f"文件数：{metadata['file_count']} ｜ 子目录：{metadata.get('child_count', 0)}")
                if metadata.get("language"):
                    head[1].caption(f"语言：{metadata['language']} ｜ 行数：{metadata.get('lines', '—')} ｜ 大小：{metadata.get('size_bytes', '—')} B")
            else:
                head[1].markdown("#### 节点详情")
                head[1].caption("选择图中的一个节点查看详情。")
        if current_flow is not None:
            st.markdown("#### 执行流程说明")
            st.caption(current_flow.label)
            if st.button("AI 解释执行流程", key="explain-flow", use_container_width=True):
                with st.spinner("基于当前执行流的真实调用关系生成解释..."):
                    try:
                        st.session_state[flow_explanation_key] = explain_service.explain_path(current_flow_context)
                    except Exception as exc:
                        error_block(exc, "执行流程解释失败")
            if st.session_state.get(flow_explanation_key):
                st.markdown(st.session_state[flow_explanation_key])
            st.markdown('<div class="hair"></div>', unsafe_allow_html=True)
        if detail is not None:
            if detail.signature:
                st.code(detail.signature, language="text")
            if detail.docstring:
                st.markdown(detail.docstring[:1000])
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
            if detail.incoming or detail.outgoing:
                st.markdown("**关系**")
                for edge in detail.incoming[:6]:
                    st.caption(f"← {edge.relation} · {edge.file_path}:{edge.line}")
                for edge in detail.outgoing[:6]:
                    st.caption(f"→ {edge.relation} · {edge.file_path}:{edge.line}")
            if st.button("AI 解释当前节点", use_container_width=True):
                with st.spinner("基于当前节点与真实源码生成解释..."):
                    try:
                        st.session_state[explanation_key] = explain_service.explain_node(detail.model_dump())
                    except Exception as exc:
                        error_block(exc, "解释失败")
            if st.session_state.get(explanation_key):
                st.markdown("#### 解释")
                st.markdown(st.session_state[explanation_key])
            if not explain_service.available:
                st.caption("当前为离线模式：显示模板摘要，不会伪装成 LLM 语义解释。")
if not st.session_state.get(detail_open_key, True):
    st.markdown(f'<button class="rp-icon-toggle rp-detail-fixed" data-target="detail_toggle" title="展开详情" aria-label="展开详情">{_PANEL_ICON}</button>', unsafe_allow_html=True)
    if st.button(" ", key="detail_toggle", help="展开详情"):
        st.session_state[detail_open_key] = True
        st.rerun()

st.caption("图谱为静态代码关系；调用图只展示可保守解析的 Python 调用，数据流不代表运行时具体值。")
