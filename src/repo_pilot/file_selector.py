"""Compact file picker for the function-level architecture view."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from repo_pilot.ui_helpers import escape_md

_FILE_PICKER_OPEN_KEY = "_rp_file_picker_open"
_FILE_PICKER_PENDING_KEY = "_rp_file_picker_pending"

_FILE_SELECTOR_CSS = """
<style>
[class*="st-key-rp-file-picker-bar"] {
    margin: 0; padding: .12rem .18rem;
    border: 1px solid var(--field-rule); border-radius: var(--rp-select-radius, 10px);
    background: var(--panel);
}
[class*="st-key-rp-file-picker-bar"] [data-testid="stHorizontalBlock"] { align-items: center; gap: .25rem !important; }
[class*="st-key-rp-file-picker-open"] button {
    min-height: 2rem !important; height: 2rem !important;
    width: 100%; justify-content: center !important;
    border: 1px solid var(--rule-strong) !important;
    border-radius: var(--rp-select-radius, 10px) !important;
    background: var(--panel) !important; color: var(--ink) !important;
    white-space: nowrap; box-shadow: none !important;
}
[class*="st-key-rp-file-picker-open"] button:hover { border-color: var(--forest) !important; color: var(--forest) !important; }
.rp-file-field {
    display: flex; align-items: center; gap: .55rem;
    min-height: 2rem; padding: .1rem .45rem;
    border: 0; background: transparent; color: var(--ink);
    overflow: hidden;
}
.rp-file-field-label { flex: 0 0 auto; color: var(--muted); font-family: var(--mono, monospace); font-size: .68rem; }
.rp-file-field-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--mono, monospace); font-size: .86rem; font-weight: 600; }
[class*="st-key-rp-file-picker-tree"] { gap: .05rem !important; }
[class*="st-key-rp-file-picker-tree"] .stButton button {
    width: 100%; justify-content: flex-start !important;
    min-height: 1.8rem !important; height: 1.8rem !important;
    padding: .1rem .4rem !important; border: 0 !important; border-radius: var(--rp-select-radius, 10px) !important;
    background: transparent !important; color: var(--ink) !important;
    font-weight: 400 !important; font-size: .84rem !important; box-shadow: none !important;
}
[class*="st-key-rp-file-picker-tree"] .stButton button:hover { background: rgba(27,33,29,.06) !important; color: var(--ink) !important; }
[class*="st-key-rp-file-picker-tree"] .stButton button[kind="primary"] { background: rgba(30,77,59,.12) !important; color: var(--ink) !important; }
[class*="st-key-rp-file-picker-tree"] .stButton button > div { justify-content: flex-start !important; text-align: left !important; }
[class*="st-key-rp-file-picker-tree"] .stButton button > div > span { justify-content: flex-start !important; }
[class*="st-key-rp-file-picker-tree"] .stButton button p { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; text-align: left; }
[class*="st-key-rp-file-picker-confirm"] button {
    min-height: 2.1rem !important; height: 2.1rem !important;
    border-radius: var(--rp-select-radius, 10px) !important;
}
</style>
"""


def _dismiss_file_picker() -> None:
    st.session_state.pop(_FILE_PICKER_OPEN_KEY, None)
    st.session_state.pop(_FILE_PICKER_PENDING_KEY, None)


def _open_file_picker() -> None:
    st.session_state[_FILE_PICKER_OPEN_KEY] = True
    st.session_state.pop(_FILE_PICKER_PENDING_KEY, None)


def _file_icon(node: dict[str, Any]) -> str:
    language = str(node.get("language") or "").lower()
    name = str(node.get("name") or "").lower()
    if language == "python" or name.endswith(".py"):
        return ":material/code:"
    if language in {"markdown", "text"} or name.endswith((".md", ".rst", ".txt")):
        return ":material/description:"
    if language in {"json", "toml", "yaml", "xml"} or name.endswith(
        (".json", ".jsonl", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".xml")
    ):
        return ":material/settings:"
    return ":material/insert_drive_file:"


def _tree_files(node: dict[str, Any]) -> list[str]:
    result: list[str] = []
    if node.get("type") == "file" and node.get("path"):
        result.append(str(node["path"]))
    for child in node.get("children") or []:
        result.extend(_tree_files(child))
    return result


@st.dialog("选择文件", width="large", on_dismiss=_dismiss_file_picker)
def _file_picker_dialog(
    tree_info: dict[str, Any],
    *,
    current: str,
    expanded: set[str],
    selected_node_key: str | None,
    state_key: str,
) -> None:
    pending = st.session_state.get(_FILE_PICKER_PENDING_KEY) or current
    if pending == current:
        st.caption(f"当前文件：`{current}`。选中文件后点击「确定」切换。")
    else:
        st.caption(f"待确认：`{pending}`（当前 `{current}`）。点击「确定」切换。")
    root = tree_info.get("tree") or {}

    def choose_file(path: str) -> None:
        st.session_state[_FILE_PICKER_PENDING_KEY] = path
        st.rerun(scope="fragment")

    def render_children(node: dict[str, Any], depth: int = 0) -> None:
        children = node.get("children") or []
        dirs = sorted(
            (item for item in children if item.get("type") == "dir"),
            key=lambda item: str(item.get("name") or "").lower(),
        )
        files = sorted(
            (item for item in children if item.get("type") != "dir"),
            key=lambda item: str(item.get("name") or "").lower(),
        )

        def row(label: str, icon: str, key: str, path: str, *, selected: bool = False) -> bool:
            spacer, content = st.columns(
                [0.04 + depth * 0.18, 10],
                gap="small",
                vertical_alignment="center",
            )
            with spacer:
                st.empty()
            with content:
                return st.button(
                    escape_md(label),
                    key=key,
                    icon=icon,
                    type="primary" if selected else "secondary",
                    use_container_width=True,
                    help=path,
                )

        for child in dirs:
            path = str(child.get("path") or "")
            is_open = path in expanded
            clicked = row(
                str(child.get("name") or path),
                ":material/folder_open:" if is_open else ":material/folder:",
                f"rp-tree-dir-{path}",
                path,
            )
            if clicked:
                if is_open:
                    expanded.discard(path)
                else:
                    expanded.add(path)
                is_open = path in expanded
            if is_open:
                render_children(child, depth + 1)
        for child in files:
            path = str(child.get("path") or "")
            if row(
                str(child.get("name") or path),
                _file_icon(child),
                f"rp-tree-file-{path}",
                path,
                selected=path == pending,
            ):
                choose_file(path)

    with st.container(height=420, border=False, key="rp-file-picker-tree"):
        render_children(root, 0)

    if tree_info.get("truncated"):
        st.caption("文件树过大，已截断显示。")
    footer = st.columns([6, 1], gap="small")
    if footer[1].button("确定", key="rp-file-picker-confirm", type="primary", use_container_width=True):
        st.session_state[state_key] = pending
        if selected_node_key:
            st.session_state[selected_node_key] = f"file:{pending}"
        st.session_state.pop(_FILE_PICKER_OPEN_KEY, None)
        st.session_state.pop(_FILE_PICKER_PENDING_KEY, None)
        st.rerun()


def render_file_selector(
    project_id: str,
    project_service: Any,
    *,
    selected_node_key: str | None = None,
    preferred_file: str | None = None,
    selected_node_id: str | None = None,
    state_key: str = "arch_file",
) -> str | None:
    """Render a compact current-file field and a dialog with an indented tree.

    The dialog is opened only on demand.  This keeps the graph above the fold
    while preserving a clear directory containment hierarchy when choosing a
    file.
    """
    st.markdown(_FILE_SELECTOR_CSS, unsafe_allow_html=True)
    try:
        tree_info = project_service.get_file_tree(project_id, max_nodes=5000)
    except Exception:
        st.session_state.pop(_FILE_PICKER_OPEN_KEY, None)
        st.session_state.pop(_FILE_PICKER_PENDING_KEY, None)
        st.info("读取文件树失败，无法选择文件。")
        return preferred_file
    root = tree_info.get("tree") or {}
    all_files = _tree_files(root)
    if not all_files:
        st.session_state.pop(_FILE_PICKER_OPEN_KEY, None)
        st.session_state.pop(_FILE_PICKER_PENDING_KEY, None)
        st.info("项目中没有可选择的文件。")
        return None

    node_file = None
    if selected_node_id:
        node_file = str(selected_node_id)[5:] if str(selected_node_id).startswith("file:") else None
        if node_file is None and str(selected_node_id).startswith("symbol:"):
            try:
                from repo_pilot.indexing.index_builder import load_index

                bundle = load_index(project_id, project_service.settings)
                symbol_id = str(selected_node_id)[len("symbol:") :]
                symbol = next((item for item in bundle.symbols if item.symbol_id == symbol_id), None)
                node_file = getattr(symbol, "file_path", None)
            except Exception:
                node_file = None
    valid = set(all_files)
    current = node_file or preferred_file or st.session_state.get(state_key)
    if current not in valid:
        if preferred_file in valid:
            current = preferred_file
        else:
            current = next(
                (item for item in all_files if item.rsplit("/", 1)[-1] in {"main.py", "app.py"}),
                None,
            )
        if current is None:
            current = next(
                (
                    item
                    for item in all_files
                    if item.endswith(".py") and not item.endswith("__init__.py")
                ),
                None,
            )
        if current is None:
            current = next((item for item in all_files if item.endswith(".py")), all_files[0])
        st.session_state[state_key] = current
    if current is not None and st.session_state.get(state_key) != current:
        st.session_state[state_key] = current
    if preferred_file is None and node_file is None:
        current = st.session_state.get(state_key) or current

    expanded_key = f"{state_key}:expanded:{project_id}"
    expanded = st.session_state.get(expanded_key)
    if not isinstance(expanded, set):
        expanded = set()
        st.session_state[expanded_key] = expanded
    if current:
        parts = str(current).split("/")
        for index in range(1, len(parts)):
            expanded.add("/".join(parts[:index]))

    name = str(current).rsplit("/", 1)[-1] if current else "未选择"
    with st.container(key="rp-file-picker-bar"):
        columns = st.columns([1, 0.36], gap="small", vertical_alignment="center")
        columns[0].markdown(
            f'<div class="rp-file-field" title="{html.escape(str(current or ""))}">'
            '<span class="rp-file-field-label">当前文件</span>'
            f'<span class="rp-file-field-name">{html.escape(name)}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        columns[1].button(
            "选择文件",
            icon=":material/folder_open:",
            key="rp-file-picker-open",
            use_container_width=True,
            on_click=_open_file_picker,
            help="打开项目文件树",
        )

    if st.session_state.get(_FILE_PICKER_OPEN_KEY):
        if st.session_state.get(_FILE_PICKER_PENDING_KEY) not in valid:
            st.session_state[_FILE_PICKER_PENDING_KEY] = current
        _file_picker_dialog(
            tree_info,
            current=current,
            expanded=expanded,
            selected_node_key=selected_node_key,
            state_key=state_key,
        )
    return current
