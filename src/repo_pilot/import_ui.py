"""Import-page helpers: upload file filtering and post-import analysis."""

from __future__ import annotations

import hashlib
from typing import Any

import pandas as pd
import streamlit as st


def _size_text(size: int) -> str:
    value = float(size or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def _upload_size(item: Any) -> int:
    try:
        return int(getattr(item, "size", None) or len(item.getbuffer()))
    except Exception:
        return 0


def _upload_name(item: Any) -> str:
    return str(getattr(item, "name", "") or "").replace("\\", "/")


def filter_uploaded_files(uploaded: list[Any] | None) -> list[Any]:
    """Let the user choose which uploaded files belong to the imported project."""
    uploaded = list(uploaded or [])
    if not uploaded:
        return []
    signature = hashlib.sha1(
        "\n".join(_upload_name(item) for item in uploaded).encode("utf-8")
    ).hexdigest()[:10]
    if len(uploaded) > 300:
        groups = sorted({_upload_name(item).split("/", 1)[0] for item in uploaded})
        selected = st.multiselect(
            "纳入导入的顶层目录 / 文件",
            groups,
            default=groups,
            key=f"upload_scope_top_{signature}",
        )
        excluded_text = st.text_area(
            "额外排除的目录或文件（每行一个相对路径）",
            key=f"upload_scope_exclude_{signature}",
            height=68,
            placeholder="例如：tests/legacy 或 docs/old.md",
        )
        excluded = [
            line.strip().replace("\\", "/").strip("/")
            for line in excluded_text.splitlines()
            if line.strip()
        ]
        selected_groups = set(selected)
        chosen = [
            item
            for item in uploaded
            if _upload_name(item).split("/", 1)[0] in selected_groups
            and not any(
                _upload_name(item) == prefix or _upload_name(item).startswith(prefix + "/")
                for prefix in excluded
            )
        ]
        st.caption(f"已选择 {len(chosen)} / {len(uploaded)} 个文件。")
        return chosen
    frame = pd.DataFrame(
        [
            {
                "纳入": True,
                "路径": _upload_name(item),
                "大小": _size_text(_upload_size(item)),
            }
            for item in uploaded
        ]
    )
    edited = st.data_editor(
        frame,
        key=f"upload_scope_editor_{signature}",
        hide_index=True,
        use_container_width=True,
        height=min(390, max(110, 35 * min(len(uploaded), 9) + 42)),
        column_config={
            "纳入": st.column_config.CheckboxColumn("纳入", help="取消勾选后该文件不会导入"),
            "路径": st.column_config.TextColumn("路径", disabled=True, width="large"),
            "大小": st.column_config.TextColumn("大小", disabled=True),
        },
    )
    try:
        chosen = [
            uploaded[int(index)]
            for index, row in edited.iterrows()
            if bool(row["纳入"])
        ]
    except Exception:
        chosen = uploaded
    st.caption(f"已选择 {len(chosen)} / {len(uploaded)} 个文件。")
    return chosen


def finish_import(services: dict[str, Any], metadata: dict[str, Any]) -> None:
    """Run the import pipeline and route to the appropriate page."""
    from repo_pilot.ui_helpers import error_block

    project_id = str(metadata.get("project_id") or "")
    if not project_id:
        st.error("导入完成但未返回项目 ID。")
        return
    st.session_state["selected_project_id"] = project_id
    try:
        with st.status("正在导入并做初步解析……", expanded=True) as run_status:
            state = services["pipeline"].run(
                project_id,
                auto_repair=True,
                progress=run_status.write,
            )
            run_status.update(label="初步解析完成", state="complete")
    except Exception as exc:
        error_block(exc, "初步解析失败")
        return
    failed = bool(state.get("required_repair")) or str(state.get("status") or "") in {
        "failed",
        "max_rounds",
    }
    target = "pages/3_Repair.py" if failed else "pages/5_Project_Explorer.py"
    st.switch_page(target)
