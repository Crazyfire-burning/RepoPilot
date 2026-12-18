"""项目探索：原有节点架构图、运行控制流图与右侧讲解。"""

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
    escape_md,
    get_services,
    hero,
    inject_css,
    selected_project_id,
    sidebar_nav,
)
from repo_pilot.file_selector import render_file_selector  # noqa: E402
from repo_pilot.qa_dialog import show_qa_dialog  # noqa: E402
from repo_pilot.visualization.plotly_graph import build_graph_figure  # noqa: E402

st.set_page_config(page_title="探索 / RepoPilot", page_icon="◫", layout="wide")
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
    [class*="st-key-node-detail-panel"] p { max-width: none; margin: .18rem 0 !important; line-height: 1.42 !important; }
    [class*="st-key-node-detail-panel"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
    [class*="st-key-node-detail-panel"] h4 { font-size: 1rem !important; line-height: 1.2 !important; margin: .35rem 0 .15rem !important; }
    [class*="st-key-node-detail-panel"] [data-testid="stCaptionContainer"] { margin-bottom: .08rem !important; }
    [class*="st-key-node-detail-panel"] [data-testid="stMarkdownContainer"] ul,
    [class*="st-key-node-detail-panel"] [data-testid="stMarkdownContainer"] ol { margin: .12rem 0 .3rem !important; padding-left: 1.1rem !important; }
    [class*="st-key-node-detail-panel"] [data-testid="stMarkdownContainer"] li { margin: .08rem 0 !important; line-height: 1.48 !important; }
    [class*="st-key-node-detail-panel"] [data-testid="stExpander"] { margin: .35rem 0 !important; }
    body:has([class*="st-key-node-detail-panel"]) .block-container { padding-right: var(--rp-right-pad, 470px) !important; }
    .rp-detail-fixed { position: fixed; top: .3rem; right: .35rem; z-index: 10000; color: #1B211D; border: 0; background: transparent; }
    .rp-panel-close { width: 1.9rem; height: 1.9rem; color: #1B211D; border: 0; background: transparent; }
    [class*="st-key-detail_toggle"], [class*="st-key-close-node-detail"] { display: none !important; }
    [class*="st-key-detail_toggle"] { position: fixed !important; top: .25rem !important; right: .35rem !important; z-index: 10000 !important; width: auto !important; }
    [class*="st-key-detail_toggle"] button { width: 2.15rem !important; height: 2.15rem !important; min-height: 2.15rem !important; padding: 0 !important; border-radius: 999px !important; background: #F6F7F1 !important; color: #1B211D !important; border: 1px solid #AEB8A9 !important; font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif !important; font-size: .8rem !important; box-shadow: none !important; }
    [class*="st-key-open_qa"] { position: fixed !important; bottom: 1.1rem !important; left: var(--rp-center-x, 50vw) !important; transform: translateX(-50%); z-index: 950; width: auto !important; }
    [class*="st-key-open_qa"] button { width: 2.75rem !important; height: 2.75rem !important; min-height: 2.75rem !important; padding: 0 !important; border-radius: 999px !important; background: var(--forest, #1E4D3B) !important; color: #F4F6EF !important; border: 0 !important; box-shadow: 0 2px 8px rgba(27,33,29,.18) !important; }
    [class*="st-key-open_qa"] button:hover { background: var(--forest-deep, #163B2D) !important; color: #FFFFFF !important; }
    [class*="st-key-open_qa"] button p { position: absolute !important; width: 1px !important; height: 1px !important; padding: 0 !important; margin: -1px !important; overflow: hidden !important; clip: rect(0,0,0,0) !important; white-space: nowrap !important; border: 0 !important; }
    body:has(.page-explorer) [data-testid="stMain"] [data-testid="stSelectbox"] [data-testid="stWidgetLabel"],
    body:has(.page-explorer) [data-testid="stMain"] [data-testid="stRadio"] [data-testid="stWidgetLabel"] { min-height: 0 !important; height: auto !important; line-height: 1.2 !important; margin-bottom: .1rem !important; padding: 0 !important; }
    body:has(.page-explorer) [data-testid="stMain"] [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] p,
    body:has(.page-explorer) [data-testid="stMain"] [data-testid="stRadio"] [data-testid="stWidgetLabel"] p { line-height: 1.2 !important; margin: 0 !important; }
    body:has(.page-explorer) [data-testid="stMain"] h3 { padding: 0 0 .25rem !important; margin: 0 !important; font-size: 1rem !important; line-height: 1.2 !important; }
    body:has(.page-explorer) [data-testid="stMain"] [data-testid="stMarkdownContainer"]:has(h3) { margin: 0 !important; min-height: 0 !important; }
    body:has(.page-explorer) .mast { margin-bottom: .2rem !important; padding-bottom: .15rem !important; }
    body:has(.page-explorer) .block-container { padding-bottom: .3rem !important; }
    </style>
    """,
    unsafe_allow_html=True,
)
hero("探索", "")

services = get_services()
graph_service = services["graph"]
explanation_service = services["explanation"]
project_id = selected_project_id()
if not project_id:
    st.info("请先在「项目管理」导入一个仓库。")
    st.stop()

index_token = graph_service.get_index_token(project_id)
prewarm_key = f"explorer:prewarmed:{project_id}:{index_token}"
if not st.session_state.get(prewarm_key):
    try:
        with st.spinner("正在准备节点与功能说明..."):
            explanation_service.prewarm(project_id)
        st.session_state[prewarm_key] = True
    except Exception as exc:
        st.caption(f"说明预生成暂不可用：{exc}")

# 视图与展开层级同一行，节省首屏高度。
if st.session_state.get("graph_view") in {"调用视图", "数据流视图"}:
    st.session_state["graph_view"] = "运行视图" if st.session_state.get("graph_view") == "调用视图" else "架构视图"
pending_arch_level = st.session_state.pop("_pending_arch_level", None)
if pending_arch_level in {"文件级", "函数级"}:
    st.session_state["arch_level"] = pending_arch_level
top = st.columns([1.35, 1.65], gap="small", vertical_alignment="center")
with top[0]:
    view_col, level_col = st.columns([1.2, 0.8], gap="small", vertical_alignment="center")
    with view_col:
        view = st.radio("视图", ["架构视图", "运行视图"], horizontal=True, key="graph_view", label_visibility="collapsed")
    arch_level = "文件级"
    if view == "架构视图":
        with level_col:
            arch_level = st.radio("架构层级", ["文件级", "函数级"], horizontal=True, key="arch_level", label_visibility="collapsed")
    depth = 2

state_prefix = f"explorer:{project_id}:{view}:{index_token}"
selected_node_key = f"{state_prefix}:selected_node_id"
detail_open_key = f"{state_prefix}:detail_open"
edge_pick_key = f"{state_prefix}:edge_pick"
search_result_key = f"{state_prefix}:search_result"
if detail_open_key not in st.session_state:
    st.session_state[detail_open_key] = True
current_flow = None
functions = graph_service.get_functions(project_id)
function_labels = {f"{item['label']} · {item['file_path']}:{item['start_line']}": item["id"] for item in functions}
default_function = next((label for label in function_labels if "main" in label), next(iter(function_labels), None))
preferred_file = None
if default_function:
    default_function_id = function_labels.get(default_function)
    default_function_item = next((item for item in functions if item["id"] == default_function_id), None)
    if default_function_item is not None:
        preferred_file = default_function_item.get("file_path")
focus_id = None
active_file = None
show_imports = False

with top[1]:
    if view == "运行视图":
        depth_label = st.selectbox("展开深度", ["1 层", "2 层", "3 层", "全部"], index=3)
        depth = None if depth_label == "全部" else int(depth_label.split()[0])
    elif arch_level == "函数级":
        active_file = render_file_selector(
            project_id,
            services["project"],
            preferred_file=preferred_file,
            selected_node_key=selected_node_key,
            selected_node_id=st.session_state.get(selected_node_key),
            state_key=f"arch_file:{project_id}",
        )
        if active_file:
            selected_for_level = st.session_state.get(selected_node_key)
            if not selected_for_level or not str(selected_for_level).startswith(("file:", "symbol:")):
                st.session_state[selected_node_key] = f"file:{active_file}"
    else:
        show_imports = st.checkbox("显示文件依赖", value=False)

if view == "架构视图":
    if arch_level == "函数级":
        if not active_file:
            st.info("请选择一个文件以查看函数级架构。")
            st.stop()
        graph = graph_service.get_function_architecture_graph(project_id, active_file)
        view_label = "架构视图 · 函数级"
    else:
        graph = graph_service.get_architecture_graph(project_id, depth=depth)
        if not show_imports:
            graph = graph.model_copy(update={"edges": [edge for edge in graph.edges if edge.relation != "imports"]})
        view_label = "架构视图"
elif view == "运行视图":
    flows = [flow for flow in graph_service.get_execution_flows(project_id) if flow.resolution == "resolved" and flow.entry_symbol_id]
    mode_row = st.columns([1.35, 1.65], gap="small", vertical_alignment="center")
    with mode_row[0]:
        mode = st.radio("运行视图模式", ["功能运行", "指定函数局部关系"], horizontal=True, key="call_mode")
    if mode == "功能运行":
        if not flows:
            mode_row[1].info("暂未识别到可靠执行入口。请切到「指定函数局部关系」手动选择函数。")
            graph = graph_service.get_call_graph(project_id, None, "callees", depth=depth)
            view_label = "运行视图 · 功能运行"
        else:
            flow_labels = {f"{flow.label} · {flow.entry_kind}": flow.flow_id for flow in flows}
            default_flow = next((label for label in flow_labels if "main" in label.lower()), next(iter(flow_labels)))
            with mode_row[1]:
                selected_flow_label = st.selectbox("功能运行", list(flow_labels), index=list(flow_labels).index(default_flow))
            focus_id = flow_labels[selected_flow_label]
            selected_flow = next(flow for flow in flows if flow.flow_id == focus_id)
            current_flow = selected_flow
            graph = graph_service.get_call_graph_for_flow(project_id, focus_id, depth=depth)
            view_label = "运行视图 · 功能运行"
    else:
        if not function_labels:
            mode_row[1].info("当前项目没有可展示的 Python 函数。")
            st.stop()
        with mode_row[1]:
            focus_label = st.selectbox("聚焦函数", list(function_labels), index=list(function_labels).index(default_function) if default_function else 0)
        focus_id = function_labels[focus_label]
        graph = graph_service.get_function_neighborhood(project_id, focus_id, "both", depth=depth)
        view_label = "运行视图 · 指定函数局部关系"

# 搜索框直接位于视图标题下方；左侧不再占用图谱面积。
st.markdown(f"### {view_label} · {len(graph.nodes)} 个节点 / {len(graph.edges)} 条边")
query = st.text_input("搜索节点", placeholder="函数、文件或目录名", key="graph_search_query", label_visibility="collapsed")
if query:
    results = graph_service.search_nodes(project_id, query)
    if results:
        labels = {f"{item['label']} · {item['kind']}": item["id"] for item in results}
        picked = st.selectbox("搜索结果", list(labels), key=search_result_key)
        if st.button("定位搜索结果", use_container_width=False):
            picked_id = labels[picked]
            if view == "架构视图" and (picked_id.startswith("symbol:") or picked_id.startswith("file:")):
                picked_file = picked_id[len("file:"):] if picked_id.startswith("file:") else None
                if picked_id.startswith("symbol:"):
                    picked_detail = graph_service.get_node_detail(project_id, picked_id)
                    picked_file = picked_detail.file_path if picked_detail is not None else None
                if picked_id.startswith("symbol:"):
                    st.session_state["_pending_arch_level"] = "函数级"
                if picked_file:
                    st.session_state[f"arch_file:{project_id}"] = picked_file
            st.session_state[selected_node_key] = picked_id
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
        if(!panel){ if(oldGrip) oldGrip.remove(); pdoc.documentElement.style.removeProperty('--rp-right-pad'); return; }
        pdoc.documentElement.style.setProperty('--rp-right-pad', (panel.getBoundingClientRect().width + 18) + "px");
        if(oldGrip && oldGrip._rpPanel !== panel) oldGrip.remove();
        const currentGrip = pdoc.querySelector('.rp-panel-grip');
        if(!currentGrip){
          const grip = pdoc.createElement('div');
          grip.className = 'rp-panel-grip';
          grip._rpPanel = panel;
          pdoc.body.appendChild(grip);
              const place = () => { const r = panel.getBoundingClientRect(); grip.style.left = (r.left - 3) + "px"; grip.style.top = r.top + "px"; grip.style.height = r.height + "px"; pdoc.documentElement.style.setProperty('--rp-right-pad', (r.width + 18) + "px"); };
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
          if(pwin.ResizeObserver) new pwin.ResizeObserver(place).observe(panel);
        } else {
          const r = panel.getBoundingClientRect();
          currentGrip.style.left = (r.left - 3) + "px";
          currentGrip.style.top = r.top + "px";
          currentGrip.style.height = r.height + "px";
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
    if previous != selected_id:
        st.session_state[selected_node_key] = selected_id
        st.session_state[detail_open_key] = True
        st.rerun()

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
                head[1].markdown(f"#### {escape_md(detail.label)}")
                metadata = detail.metadata or {}
                meta_bits = [str(detail.kind)]
                if detail.file_path:
                    location = f"`{detail.file_path}`"
                    if detail.start_line or detail.end_line:
                        location += f":{detail.start_line or '—'}–{detail.end_line or '—'}"
                    meta_bits.append(location)
                if metadata.get("language"):
                    meta_bits.append(str(metadata["language"]))
                if metadata.get("lines") is not None:
                    meta_bits.append(f"{metadata['lines']} 行")
                if metadata.get("size_bytes") is not None:
                    meta_bits.append(f"{metadata['size_bytes']} B")
                if metadata.get("file_count") is not None:
                    meta_bits.append(f"文件 {metadata['file_count']}")
                if metadata.get("child_count") is not None and str(detail.kind) != "file":
                    meta_bits.append(f"子目录 {metadata['child_count']}")
                head[1].caption(" · ".join(meta_bits))
            else:
                head[1].markdown("#### 节点详情")
                head[1].caption("选择图中的一个节点查看详情。")
        if current_flow is not None:
            st.markdown("#### 执行流程说明")
            st.caption(escape_md(current_flow.label))
            try:
                flow_explanation = explanation_service.flow_explanation(project_id, current_flow.flow_id)
                st.markdown(flow_explanation["text"])
            except Exception as exc:
                error_block(exc, "读取功能说明失败")
            if explanation_service.available:
                if st.button("AI 精炼功能说明", key="explain-flow", use_container_width=True):
                    try:
                        with st.spinner("基于当前功能的真实调用关系精炼说明..."):
                            explanation_service.flow_explanation(
                                project_id, current_flow.flow_id, use_llm=True, refresh=True
                            )
                        st.rerun()
                    except Exception as exc:
                        error_block(exc, "功能说明精炼失败")
            st.markdown('<div class="hair"></div>', unsafe_allow_html=True)
        if detail is not None:
            try:
                node_explanation = explanation_service.node_explanation(project_id, detail.id)
                st.markdown("#### 节点说明")
                st.markdown(node_explanation["text"])
            except Exception as exc:
                error_block(exc, "读取节点说明失败")
            if detail.source:
                with st.expander("源码片段", expanded=False):
                    st.code(detail.source, language="python" if detail.language == "python" else "text")
            if explanation_service.available:
                if st.button("AI 精炼当前节点", use_container_width=True):
                    try:
                        with st.spinner("基于当前节点与真实源码精炼说明..."):
                            explanation_service.node_explanation(
                                project_id, detail.id, use_llm=True, refresh=True
                            )
                        st.rerun()
                    except Exception as exc:
                        error_block(exc, "节点说明精炼失败")
if not st.session_state.get(detail_open_key, True):
    st.markdown(f'<button class="rp-icon-toggle rp-detail-fixed" data-target="detail_toggle" title="展开详情" aria-label="展开详情">{_PANEL_ICON}</button>', unsafe_allow_html=True)
    if st.button(" ", key="detail_toggle", help="展开详情"):
        st.session_state[detail_open_key] = True
        st.rerun()

if st.button(
    "询问 CodeAgent",
    icon=":material/arrow_upward:",
    key=f"open_qa_{project_id}",
    type="primary",
):
    st.session_state["_rp_qa_dialog_open"] = True
    st.rerun()

if st.session_state.get("_rp_qa_dialog_open"):
    bits: list[str] = []
    if selected_node_id:
        current_node = next((node for node in graph.nodes if node.id == selected_node_id), None)
        if current_node is not None:
            bits.append(current_node.label)
    if current_flow is not None:
        bits.append("功能 " + current_flow.label)
    show_qa_dialog(
        services,
        project_id,
        selected_node_id=selected_node_id,
        selected_flow_id=current_flow.flow_id if current_flow is not None else None,
        context_label=" · ".join(bits) or None,
    )
