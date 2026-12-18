"""Streamlit 页面可运行性测试（AppTest，无需浏览器）。"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _app_test(relative_path: str):
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(str(ROOT / relative_path), default_timeout=60)


def test_entry_and_empty_pages(isolated_workspace):
    entry = _app_test("app.py")
    entry.run()
    assert not entry.exception, f"app.py 运行异常：{entry.exception}"
    rendered = "\n".join(str(item.value) for item in entry.markdown)
    assert "从代码关系开始" not in rendered
    assert "探索" in rendered

    for path in ["pages/1_Projects.py", "pages/2_Workbench.py", "pages/3_Approval.py", "pages/3_Repair.py", "pages/4_Reports.py", "pages/5_Project_Explorer.py"]:
        app = _app_test(path)
        app.run()
        assert not app.exception, f"{path} 运行异常：{app.exception}"


def test_pages_after_import(services, import_fixture):
    metadata = import_fixture("python_demo")
    project_id = metadata["project_id"]

    projects_page = _app_test("pages/1_Projects.py")
    projects_page.run()
    assert not projects_page.exception

    workbench = _app_test("pages/2_Workbench.py")
    workbench.run()
    assert not workbench.exception

    explorer = _app_test("pages/5_Project_Explorer.py")
    explorer.run()
    assert not explorer.exception

    repair = _app_test("pages/3_Repair.py")
    repair.run()
    assert not repair.exception


def test_approval_page_with_pending(services, import_demo):
    metadata = import_demo("python_inventory_bug", "ui-approval")
    project_id = metadata["project_id"]
    result = services["task"].start_run(
        project_id, "修复 calculate_total 越界问题", "bug_fix"
    )
    assert result["awaiting_approval"]

    page = _app_test("pages/3_Approval.py")
    page.run()
    assert not page.exception
    labels = [button.label for button in page.button]
    assert any("批准并应用" in label for label in labels)


def test_reports_page_after_run(services, import_demo):
    metadata = import_demo("python_task_manager", "ui-report")
    project_id = metadata["project_id"]
    result = services["task"].start_run(
        project_id, "这个项目有哪些模块？", "understand"
    )
    assert not result["error"]
    page = _app_test("pages/4_Reports.py")
    page.run()
    assert not page.exception


def test_explorer_keeps_original_graph_views_and_removes_dataflow(services, import_demo):
    import_demo("python_inventory_bug", "ui-graph")
    page = _app_test("pages/5_Project_Explorer.py")
    page.run()
    assert not page.exception
    radios = {radio.label: radio for radio in page.radio}
    assert list(radios["视图"].options) == ["架构视图", "运行视图"]
    assert list(radios["架构层级"].options) == ["文件级", "函数级"]
    radios["架构层级"].set_value("函数级").run()
    assert not page.exception
    assert not any("文件选择器" in expander.label for expander in page.expander)
    assert any(button.label == "选择文件" for button in page.button)
    markdown_text = "\n".join(str(item.value) for item in page.markdown)
    assert "main.py" in markdown_text
    picker_button = next(button for button in page.button if button.label == "选择文件")
    picker_button.click().run()
    assert not page.exception
    assert any(button.label == "README.md" for button in page.button)
    next(button for button in page.button if button.label == "README.md").click().run()
    assert not page.exception
    assert any(button.label == "确定" for button in page.button)
    next(button for button in page.button if button.label == "确定").click().run()
    assert not page.exception
    markdown_text = "\n".join(str(item.value) for item in page.markdown)
    assert "README.md" in markdown_text


def test_project_import_is_an_upload_only_dialog(isolated_workspace):
    page = _app_test("pages/1_Projects.py")
    page.run()
    assert not page.exception
    import_button = next(button for button in page.button if button.label == "导入项目")
    import_button.click().run()
    assert not page.exception
    assert len(page.file_uploader) == 1
    assert any(item.label == "项目名称" for item in page.text_input)
    assert not any(item.label == "本机项目路径" for item in page.text_input)
    assert not any(item.label in {"本机目录", "上传目录", "内置演示项目"} for item in page.tabs)
    rendered = "\n".join(str(item.value) for item in page.caption)
    assert "从电脑上传" in rendered


def test_explorer_run_view_keeps_labels_and_moves_mode_selector(services, import_demo):
    import_demo("python_inventory_bug", "ui-run-controls")
    page = _app_test("pages/5_Project_Explorer.py")
    page.run()
    assert not page.exception
    next(radio for radio in page.radio if radio.label == "视图").set_value("运行视图").run()
    assert not page.exception
    assert any(selectbox.label == "展开深度" for selectbox in page.selectbox)
    mode = next(radio for radio in page.radio if radio.label == "运行视图模式")
    assert any(selectbox.label == "功能运行" for selectbox in page.selectbox)
    mode.set_value("指定函数局部关系").run()
    assert not page.exception
    assert any(selectbox.label == "聚焦函数" for selectbox in page.selectbox)
    captions = "\n".join(str(item.value) for item in page.caption)
    assert "函数局部关系：显示" not in captions


def test_explorer_search_switches_to_function_level_without_state_error(services, import_demo):
    import_demo("python_inventory_bug", "ui-search")
    page = _app_test("pages/5_Project_Explorer.py")
    page.run()
    search = next(item for item in page.text_input if item.label == "搜索节点")
    search.set_value("calculate_total").run()
    assert not page.exception
    result = next(item for item in page.selectbox if item.label == "搜索结果")
    option = next(item for item in result.options if "calculate_total" in item)
    result.set_value(option).run()
    next(item for item in page.button if item.label == "定位搜索结果").click().run()
    assert not page.exception
    assert next(item for item in page.radio if item.label == "架构层级").value == "函数级"
    texts = [str(item.value) for item in page.markdown]
    assert any("calculate_total" in text and "输入" in text for text in texts)


def test_repair_page_shows_pipeline_chat_and_file_viewer(services, import_demo):
    metadata = import_demo("python_inventory_bug", "ui-repair-pipeline")
    state = services["pipeline"].run(metadata["project_id"], auto_repair=True)
    assert state["status"] == "repaired"
    page = _app_test("pages/3_Repair.py")
    page.run()
    assert not page.exception
    labels = [button.label for button in page.button]
    assert any("初步解析报告" in label for label in labels)
    assert any("Patch Diff" in label for label in labels)
    report = next(button for button in page.button if "初步解析报告" in button.label)
    report.click().run()
    assert not page.exception
    texts = [str(item.value) for item in page.markdown] + [
        str(item.value) for item in page.caption
    ]
    assert any("测试 / 检查结果" in text for text in texts)


def test_upload_filter_defaults_to_all_files():
    from streamlit.testing.v1 import AppTest

    def app():
        import streamlit as st
        from repo_pilot.import_ui import filter_uploaded_files

        class Upload:
            def __init__(self, name, data):
                self.name = name
                self._data = data

            def getbuffer(self):
                return self._data

        selected = filter_uploaded_files(
            [Upload("pkg/a.py", b"a"), Upload("pkg/b.py", b"bb")]
        )
        st.session_state["rp_upload_selected"] = [item.name for item in selected]

    at = AppTest.from_function(app)
    at.run()
    assert not at.exception
    assert at.session_state["rp_upload_selected"] == ["pkg/a.py", "pkg/b.py"]
