"""RuntimeDiagnosticService 的确定性检查。"""

from __future__ import annotations

from repo_pilot.services.runtime_diagnostic import RuntimeDiagnosticService


def test_runtime_diagnostics_reports_checks(services, import_demo):
    metadata = import_demo("python_inventory_bug", "诊断项目")
    result = RuntimeDiagnosticService(services["settings"], services["manager"]).diagnose(metadata["project_id"])
    assert result["project_id"] == metadata["project_id"]
    assert result["checks"]
    assert result["python"]["version"]
    assert "declared" in result["dependencies"]
    assert result["configs"]


def test_runtime_diagnostics_parses_traceback(services, import_demo):
    metadata = import_demo("python_inventory_bug", "日志项目")
    log = 'Traceback (most recent call last):\n  File "inventory/service.py", line 11, in calculate_total\nIndexError: list index out of range'
    result = RuntimeDiagnosticService(services["settings"], services["manager"]).diagnose(metadata["project_id"], user_log=log)
    assert result["user_log"]["file"] == "inventory/service.py"
    assert result["user_log"]["line"] == 11
    assert result["user_log"]["error_type"] == "IndexError"
