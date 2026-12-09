"""MCP Server / Client 工具发现与调用测试（需要启动子进程）。"""

from __future__ import annotations

import pytest


def _has_mcp() -> bool:
    try:
        import mcp  # noqa: F401

        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _has_mcp(), reason="mcp SDK 未安装")


def test_mcp_tool_discovery_and_calls(services, import_fixture):
    from repo_pilot.mcp.client import MCPClient, mcp_selftest

    metadata = import_fixture("python_demo")
    project_id = metadata["project_id"]
    client = MCPClient(services["settings"])
    try:
        client.start(timeout=90)
        tools = client.list_tools()
        names = {tool["name"] for tool in tools}
        assert {
            "list_files",
            "read_file",
            "search_code",
            "get_project_summary",
            "find_symbol",
        } <= names

        read = client.call("read_file", {"project_id": project_id, "relative_path": "app.py"})
        assert read["ok"] and "UserService" in read["content"]

        symbol = client.call(
            "find_symbol", {"project_id": project_id, "symbol_name": "UserService"}
        )
        assert symbol["ok"] and symbol["items"]

        denied = client.call(
            "read_file", {"project_id": project_id, "relative_path": "../../secret.txt"}
        )
        assert not denied["ok"]

        missing_arg = client.call("read_file", {"project_id": project_id})
        assert not missing_arg["ok"]
        assert missing_arg.get("error")

        summary = client.call("get_project_summary", {"project_id": project_id})
        assert summary["ok"] and summary["summary"]["file_count"] >= 5
    finally:
        client.close()

    selftest = mcp_selftest(project_id, services["settings"])
    assert selftest["ok"]
    assert len(selftest["tools"]) >= 5

    bundle = services["settings"].projects_dir / project_id / "index" / "manifest.json"
    assert bundle.exists()
