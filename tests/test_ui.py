"""Streamlit 页面可运行性测试（AppTest，无需浏览器）。"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _app_test(relative_path: str):
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(str(ROOT / relative_path), default_timeout=60)


def test_home_and_empty_pages(isolated_workspace):
    for path in ["app.py", "pages/1_Projects.py", "pages/2_Workbench.py", "pages/3_Approval.py", "pages/4_Reports.py", "pages/5_Project_Explorer.py"]:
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
