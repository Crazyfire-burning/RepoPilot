"""Upload-only project import dialog."""

from __future__ import annotations

from typing import Any

import streamlit as st

from repo_pilot.import_ui import filter_uploaded_files, finish_import

_IMPORT_DIALOG_OPEN_KEY = "_rp_import_dialog_open"


def _dismiss_import_dialog() -> None:
    st.session_state.pop(_IMPORT_DIALOG_OPEN_KEY, None)


def open_import_dialog() -> None:
    st.session_state[_IMPORT_DIALOG_OPEN_KEY] = True
    st.session_state.pop("_rp_file_picker_open", None)
    st.session_state.pop("_rp_file_picker_pending", None)


def _close_import_dialog() -> None:
    st.session_state.pop(_IMPORT_DIALOG_OPEN_KEY, None)
    st.rerun()


@st.dialog(
    "导入项目",
    width="medium",
    on_dismiss=_dismiss_import_dialog,
)
def _import_project_dialog(services: dict[str, Any]) -> None:
    from repo_pilot.ui_helpers import error_block

    st.caption("从电脑上传整个项目文件夹；保留相对路径，导入后立即建立索引。")
    name = st.text_input(
        "项目名称",
        key="rp-import-project-name",
    )
    with st.container(border=True, key="rp-import-source"):
        st.markdown('<div class="rp-import-source-title">来源文件夹</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "从电脑选择项目文件夹",
            accept_multiple_files="directory",
            key="rp-import-upload",
            label_visibility="collapsed",
        )
        if not uploaded:
            st.caption("尚未选择文件夹。")
        else:
            st.caption(f"已选择 {len(uploaded)} 个文件。")

    selected = []
    if uploaded:
        with st.expander(f"筛选文件（{len(uploaded)} 个）", expanded=False):
            selected = filter_uploaded_files(uploaded)
        st.caption(f"将导入 {len(selected)} / {len(uploaded)} 个文件。")

    actions = st.columns([3, 1, 1], gap="small")
    if actions[1].button("取消", key="rp-import-cancel", use_container_width=True):
        _close_import_dialog()
    if actions[2].button(
        "导入并建立索引",
        key="rp-import-start",
        type="primary",
        use_container_width=True,
        disabled=not selected,
    ):
        try:
            metadata = services["project"].import_uploaded_directory(
                selected,
                name.strip() or None,
            )
            st.session_state.pop(_IMPORT_DIALOG_OPEN_KEY, None)
            finish_import(services, metadata)
        except Exception as exc:
            error_block(exc, "上传导入失败")


def show_import_dialog(services: dict[str, Any]) -> None:
    _import_project_dialog(services)
