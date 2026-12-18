"""修复页：导入流水线的群聊式报告，以及右侧文件查看器。"""

from __future__ import annotations

import html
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
    page_link,
    selected_project_id,
    sidebar_nav,
)
from repo_pilot.qa_dialog import show_qa_dialog  # noqa: E402

st.set_page_config(page_title="修复 / RepoPilot", page_icon="◫", layout="wide")
inject_css()
sidebar_nav("repair")
st.markdown(
    """
    <style>
    [class*="st-key-repair-file-panel"] {
        position: fixed !important; top: 0; right: 0; width: min(460px, 44vw);
        height: 100vh; overflow-y: auto; overflow-x: hidden; z-index: 9999; direction: ltr;
        background: var(--panel, #F6F7F1); border-left: 1px solid var(--ink, #1B211D);
        padding: .65rem .9rem 1rem; box-shadow: -8px 0 28px rgba(27,33,29,.14);
        scrollbar-gutter: stable;
    }
    [class*="st-key-repair-file-panel"] .stButton button { min-height: 1.8rem; font-size: .78rem; }
    body:has([class*="st-key-repair-file-panel"]) .block-container { padding-right: var(--rp-repair-right-pad, 478px) !important; }
    .rp-repair-file-grip { position: fixed; width: 6px; z-index: 10002; cursor: ew-resize; background: transparent; }
    .rp-repair-file-grip:hover { background: var(--brass, #C9A45C); }
    [class*="st-key-repair-file-head"] {
        position: sticky !important; top: 0; z-index: 30; background: var(--panel, #F6F7F1);
        padding: .1rem 0 .25rem; margin: 0 0 .35rem; border-bottom: 1px solid var(--rule, #C6CDC1);
    }
    [class*="st-key-repair-file-head"] [data-testid="stVerticalBlock"] { gap: .02rem !important; }
    [class*="st-key-repair_file_close"] button,
    [class*="st-key-repair_close_file"] button {
        width: 1.9rem !important; height: 1.9rem !important; min-height: 1.9rem !important; padding: 0 !important;
        border-radius: 999px !important; background: var(--panel, #F6F7F1) !important;
        color: var(--ink, #1B211D) !important; border: 1px solid var(--rule-strong, #AEB8A9) !important;
        box-shadow: none !important;
    }
    [class*="st-key-repair_file_close"] button p,
    [class*="st-key-repair_close_file"] button p {
        position: absolute !important; width: 1px !important; height: 1px !important; padding: 0 !important;
        margin: -1px !important; overflow: hidden !important; clip: rect(0,0,0,0) !important;
        white-space: nowrap !important; border: 0 !important;
    }
    [class*="st-key-rp-repair-msg"] {
        background: var(--panel, #F6F7F1) !important;
        border: 1px solid var(--rule-strong, #AEB8A9) !important;
        border-radius: 2px !important;
        padding: .55rem .75rem .6rem !important;
    }
    [class*="st-key-rp-repair-msg"] .rp-msg-head { display: flex; align-items: center; gap: .5rem; margin-bottom: .15rem; }
    [class*="st-key-rp-repair-msg"] [data-testid="stMarkdownContainer"]:has(.rp-msg-head) { margin-bottom: 0 !important; }
    .rp-msg-avatar {
        width: 1.55rem; height: 1.55rem; border-radius: 999px; display: inline-flex; align-items: center;
        justify-content: center; color: #F7F8F3; font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: .74rem; font-weight: 700; flex: 0 0 auto;
    }
    .rp-msg-code .rp-msg-avatar { background: #1E4D3B; }
    .rp-msg-repair .rp-msg-avatar { background: #B2492F; }
    .rp-msg-test .rp-msg-avatar { background: #3D6FA8; }
    .rp-msg-system .rp-msg-avatar { background: #5D675F; }
    .rp-msg-role { font-family: "Segoe UI Variable", "Segoe UI", sans-serif; font-size: .82rem; font-weight: 600; color: var(--ink, #1B211D); }
    .rp-msg-title { color: var(--muted, #5D675F); font-size: .74rem; }
    .rp-pipeline-status { color: var(--muted, #5D675F); font-family: "Cascadia Mono", Consolas, monospace; font-size: .72rem; margin: .15rem 0 .6rem; }
    .rp-file-button-label { display: flex; align-items: center; gap: .4rem; }
    [class*="st-key-open_qa"] { position: fixed !important; bottom: 1.1rem !important; left: var(--rp-center-x, 50vw) !important; transform: translateX(-50%); z-index: 950; width: auto !important; }
    [class*="st-key-open_qa"] button { width: 2.75rem !important; height: 2.75rem !important; min-height: 2.75rem !important; padding: 0 !important; border-radius: 999px !important; background: var(--forest, #1E4D3B) !important; color: #F4F6EF !important; border: 0 !important; box-shadow: 0 2px 8px rgba(27,33,29,.18) !important; }
    [class*="st-key-open_qa"] button p { position: absolute !important; width: 1px !important; height: 1px !important; padding: 0 !important; margin: -1px !important; overflow: hidden !important; clip: rect(0,0,0,0) !important; white-space: nowrap !important; border: 0 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

services = get_services()
pipeline = services["pipeline"]
project_id = selected_project_id()
if not project_id:
    hero("修复", "")
    st.info("请先在「项目导入」中导入项目。左侧项目记录也会列出已有项目。")
    st.stop()

project = services["project"].get_project(project_id)
if st.session_state.get("_repair_page_project_id") != project_id:
    st.session_state["_repair_page_project_id"] = project_id
    st.session_state.pop("selected_repair_path", None)
PIPELINE_STATUS = {
    "passed": "初步解析通过",
    "repaired": "已通过自动修复验证",
    "failed": "初步解析未通过",
    "max_rounds": "达到最大循环次数",
    "running": "分析进行中",
}
state = pipeline.load_state(project_id) or {}
hero("修复", str(project.get("name") or project_id))
status = str(state.get("status") or "")
if status:
    st.markdown(
        f'<div class="rp-pipeline-status">初步解析：{html.escape(PIPELINE_STATUS.get(status, status))}'
        + (f" · 最近验证运行 <code>{html.escape(str(state.get('last_verified_run_id')))}</code>" if state.get("last_verified_run_id") else "")
        + "</div>",
        unsafe_allow_html=True,
    )

if not state:
    st.info("该项目还没有导入流水线记录。")
    if st.button("开始初步解析", type="primary", key="repair_start_pipeline"):
        try:
            with st.status("CodeAgent 正在初步解析项目...", expanded=True) as run_status:
                pipeline.run(project_id, auto_repair=True, progress=run_status.write)
                run_status.update(label="初步解析完成", state="complete")
        except Exception as exc:
            error_block(exc, "初步解析失败")
        else:
            st.rerun()
    st.caption("手动修复工作流仍在「AI 工作台」；本页显示导入流水线的群聊记录与文件。")
    st.stop()


def _kind(role: str) -> str:
    return {
        "CodeAgent": "code",
        "RepairAgent": "repair",
        "TestAgent": "test",
    }.get(role, "system")


def _avatar(role: str) -> str:
    return {
        "CodeAgent": "C",
        "RepairAgent": "R",
        "TestAgent": "T",
    }.get(role, ">")


def _file_icon(name: str) -> str:
    lower = name.lower()
    if lower.endswith((".md", ".rst", ".txt")):
        return ":material/description:"
    if lower.endswith((".json", ".jsonl")):
        return ":material/data_object:"
    if lower.endswith((".py", ".diff", ".patch", ".js", ".ts", ".java", ".c", ".cpp", ".h")):
        return ":material/code:"
    return ":material/insert_drive_file:"


def _render_messages(messages: list[dict], project_id: str, project_root: Path) -> None:
    for index, message in enumerate(messages):
        role = str(message.get("role") or "System")
        kind = _kind(role)
        title = str(message.get("title") or "")
        text = str(message.get("text") or "")
        message_id = str(message.get("id") or index)
        with st.container(border=False, key=f"rp-repair-msg-{index}-{message_id}"):
            st.markdown(
                f'<div class="rp-msg-head rp-msg-{kind}">'
                f'<span class="rp-msg-avatar">{html.escape(_avatar(role))}</span>'
                f'<span class="rp-msg-role">{html.escape(role)}</span>'
                f'<span class="rp-msg-title">{html.escape(title)}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
            if text:
                st.markdown(text)
            attachments = message.get("attachments") or []
            for attachment_index, attachment in enumerate(attachments):
                attachment_path = str(attachment.get("path") or "")
                if not attachment_path:
                    continue
                if not (project_root / attachment_path).is_file():
                    continue
                name = str(attachment.get("name") or Path(attachment_path).name)
                label = str(attachment.get("label") or "文件")
                selected = st.session_state.get("selected_repair_path") == attachment_path
                if st.button(
                    f"{label} · {name}",
                    key=f"repair_file_{index}_{attachment_index}",
                    icon=_file_icon(name),
                    type="primary" if selected else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["selected_repair_path"] = attachment_path
                    st.rerun()


messages = list(state.get("messages") or [])
project_root = services["manager"].get_project_root(project_id)

# 进入页面时，右侧文件面板默认关闭；点击文件附件后打开。
_render_messages(messages, project_id, project_root)
st.markdown('<hr>', unsafe_allow_html=True)
with st.expander("更多修复入口", expanded=False):
    page_link("pages/2_Workbench.py", label="AI 工作台（手动任务）")
    page_link("pages/3_Approval.py", label="Patch 审批")
    page_link("pages/4_Reports.py", label="历史运行报告")
    page_link("pages/1_Projects.py", label="项目管理")

# --------------------------------------------------------------------------- file viewer
selected_path = st.session_state.get("selected_repair_path")
if selected_path and not (project_root / str(selected_path)).is_file():
    st.session_state.pop("selected_repair_path", None)
    selected_path = None

if selected_path:
    file_name = Path(selected_path).name
    with st.container(key="repair-file-panel"):
        with st.container(key="repair-file-head"):
            head = st.columns([1, 12], gap="small")
            if head[0].button(
                "收起文件",
                key="repair_file_close",
                icon=":material/chevron_right:",
                help="收起文件",
            ):
                st.session_state.pop("selected_repair_path", None)
                st.rerun()
            head[1].markdown(f"#### {html.escape(file_name)}")
            head[1].caption(f"`{selected_path}`")
        try:
            artifact = pipeline.load_artifact(project_id, str(selected_path))
        except Exception as exc:
            error_block(exc, "读取文件失败")
        else:
            if artifact.get("truncated"):
                st.caption(f"内容较长，仅显示前 120000 字符（共 {artifact.get('chars', '—')} 字符）。")
            if artifact.get("binary"):
                st.info(artifact.get("content") or "二进制文件，不展示内容。")
            else:
                content = str(artifact.get("content") or "")
                lower = str(selected_path).lower()
                if lower.endswith(".md"):
                    st.markdown(content)
                elif lower.endswith(".diff") or lower.endswith(".patch"):
                    st.code(content, language="diff")
                elif lower.endswith(".py"):
                    st.code(content, language="python")
                elif lower.endswith((".json", ".jsonl")):
                    st.code(content, language="json")
                else:
                    st.code(content, language="text")

if selected_path:
    components.html(
        """
        <script>
        (function(){
          const pdoc = window.parent.document;
          const pwin = window.parent;
          function setup(){
            const panel = pdoc.querySelector('[class*="st-key-repair-file-panel"]');
            const oldGrip = pdoc.querySelector('.rp-repair-file-grip');
            if(!panel){ if(oldGrip) oldGrip.remove(); pdoc.documentElement.style.removeProperty('--rp-repair-right-pad'); return; }
            pdoc.documentElement.style.setProperty('--rp-repair-right-pad', (panel.getBoundingClientRect().width + 18) + "px");
            if(oldGrip && oldGrip._rpPanel !== panel) oldGrip.remove();
            const currentGrip = pdoc.querySelector('.rp-repair-file-grip');
            if(!currentGrip){
              const grip = pdoc.createElement('div');
              grip.className = 'rp-repair-file-grip';
              grip._rpPanel = panel;
              pdoc.body.appendChild(grip);
              const place = () => { const r = panel.getBoundingClientRect(); grip.style.left = (r.left - 3) + "px"; grip.style.top = r.top + "px"; grip.style.height = r.height + "px"; pdoc.documentElement.style.setProperty('--rp-repair-right-pad', (r.width + 18) + "px"); };
              place();
              grip.addEventListener('pointerdown', function(ev){
                ev.preventDefault();
                const startX = ev.clientX;
                const startWidth = panel.getBoundingClientRect().width;
                const move = function(e){
                  const width = Math.min(Math.max(startWidth + (startX - e.clientX), 320), Math.min(900, pwin.innerWidth - 40));
                  panel.style.width = width + "px";
                  place();
                };
                const up = function(){ pdoc.removeEventListener('pointermove', move); pdoc.removeEventListener('pointerup', up); };
                pdoc.addEventListener('pointermove', move);
                pdoc.addEventListener('pointerup', up);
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
          setup();
          new MutationObserver(setup).observe(pdoc.body, {childList:true, subtree:true});
        })();
        </script>
        """,
        height=0,
    )

if st.button(
    "询问 CodeAgent",
    icon=":material/arrow_upward:",
    key=f"open_qa_repair_{project_id}",
    type="primary",
):
    st.session_state["_rp_qa_dialog_open"] = True
    st.rerun()

if st.session_state.get("_rp_qa_dialog_open"):
    show_qa_dialog(services, project_id, context_label="修复会话")
