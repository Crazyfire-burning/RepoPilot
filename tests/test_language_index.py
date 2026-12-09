"""多语言扫描、符号提取、依赖解析与工具测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from repo_pilot.indexing.index_builder import load_index
from repo_pilot.schemas.repair import ValidationCommand
from repo_pilot.tools.registry import ToolContext, ToolRegistry
from repo_pilot.tools.test_tools import execute_command


def _context(services, project_id: str) -> ToolContext:
    manager = services["manager"]
    return ToolContext(
        project_id=project_id,
        project_root=manager.get_project_root(project_id),
        working=manager.working_access(project_id),
        source=manager.source_access(project_id),
        bundle=load_index(project_id, services["settings"]),
        settings=services["settings"],
        manager=manager,
    )


def test_python_index_and_imports(services, import_fixture):
    metadata = import_fixture("python_demo")
    project_id = metadata["project_id"]
    bundle = load_index(project_id, services["settings"])

    assert bundle.symbol_index.find("UserService", exact=True)
    service_symbol = bundle.symbol_index.find("UserService", exact=True)[0]
    assert service_symbol.kind == "class"
    assert service_symbol.file_path == "services/user_service.py"
    assert service_symbol.docstring and "用户登录" in service_symbol.docstring

    login_symbols = bundle.symbol_index.find("login", exact=True)
    assert any(symbol.kind == "method" and symbol.parent_symbol == "UserService" for symbol in login_symbols)

    entrypoints = [entry for entry in bundle.entrypoints if entry.path == "app.py"]
    assert any(entry.kind == "python_main" for entry in entrypoints)
    module_symbols = [symbol for symbol in bundle.symbols if symbol.kind == "module"]
    assert any(symbol.qualified_name == "app" for symbol in module_symbols)

    resolved = [
        record
        for record in bundle.imports
        if record.source_file == "services/user_service.py" and record.module == "models.user"
    ]
    assert resolved and resolved[0].resolution == "internal"
    assert resolved[0].resolved_path == "models/user.py"

    diagnostics = [item for item in bundle.diagnostics if item.path == "broken.py"]
    assert diagnostics, "语法错误文件应产生诊断"


def test_java_index(services, import_fixture):
    metadata = import_fixture("java_demo")
    bundle = load_index(metadata["project_id"], services["settings"])
    classes = bundle.symbol_index.find("UserService", exact=True)
    assert classes and classes[0].kind == "class"
    assert classes[0].file_path.endswith("com/demo/service/UserService.java")
    methods = bundle.symbol_index.find("login", exact=True)
    assert any(symbol.kind == "method" for symbol in methods)
    entrypoints = [entry for entry in bundle.entrypoints if entry.kind == "java_main"]
    assert entrypoints and "App" in entrypoints[0].name
    imports = [
        record for record in bundle.imports if record.source_file.endswith("UserService.java")
    ]
    assert any(record.resolution == "internal" for record in imports)


def test_javascript_index(services, import_fixture):
    metadata = import_fixture("js_demo")
    bundle = load_index(metadata["project_id"], services["settings"])
    assert bundle.symbol_index.find("Greeter", exact=True)
    assert bundle.symbol_index.find("greet", exact=True)
    package_entries = [entry for entry in bundle.entrypoints if entry.kind == "js_package_main"]
    assert package_entries and package_entries[0].name == "src/index.js"
    imports = [
        record for record in bundle.imports if record.source_file == "src/index.js"
    ]
    assert imports and imports[0].resolution == "internal"
    assert imports[0].resolved_path == "src/greet.js"


def test_cpp_index(services, import_fixture):
    metadata = import_fixture("cpp_demo")
    bundle = load_index(metadata["project_id"], services["settings"])
    assert bundle.symbol_index.find("Calculator", exact=True)
    assert any(entry.kind == "cpp_main" for entry in bundle.entrypoints)
    includes = [
        record for record in bundle.imports if record.source_file == "src/main.cpp"
    ]
    assert any(record.module == "math_utils.h" and record.resolution == "internal" for record in includes)
    assert any(symbol.name == "square" for symbol in bundle.symbols)


def test_unsupported_language_is_explicit(services, isolated_workspace, tmp_path):
    source = tmp_path / "mixed"
    source.mkdir()
    (source / "main.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
    (source / "lib.rs").write_text("pub fn rust_fn() {}\n", encoding="utf-8")
    metadata = services["project"].import_local_directory(str(source), "mixed")
    bundle = load_index(metadata["project_id"], services["settings"])
    rust = next(record for record in bundle.files if record.path == "lib.rs")
    assert rust.language == "unknown"
    assert all(symbol.file_path != "lib.rs" for symbol in bundle.symbols)


def test_tools_read_search_and_dependencies(services, import_fixture):
    metadata = import_fixture("python_demo")
    context = _context(services, metadata["project_id"])
    registry = ToolRegistry(context).register_defaults()

    summary = registry.call("get_project_summary", {})
    assert summary["ok"] and summary["summary"]["file_count"] >= 5

    files = registry.call("list_files", {"recursive": True})
    assert files["ok"] and any(item["path"] == "app.py" for item in files["items"])

    read = registry.call("read_file", {"relative_path": "app.py", "start_line": 1, "end_line": 3})
    assert read["ok"] and "UserService" in read["content"]

    denied = registry.call("read_file", {"relative_path": "../README.md"})
    assert not denied["ok"]

    search = registry.call("search_code", {"query": "class UserService"})
    assert search["ok"] and search["items"]
    assert search["items"][0]["path"] == "services/user_service.py"

    symbol = registry.call("find_symbol", {"symbol_name": "UserService"})
    assert symbol["ok"] and symbol["items"]

    context_result = registry.call(
        "get_symbol_context", {"symbol_name": "login", "context_lines": 2}
    )
    assert context_result["ok"] and "def login" in context_result["content"]

    deps = registry.call(
        "get_dependencies", {"path": "services/user_service.py"}
    )
    assert deps["ok"] and deps["items"]

    entries = registry.call("get_entrypoints", {})
    assert entries["ok"] and entries["items"]


def test_test_executor_whitelist(services, import_fixture):
    metadata = import_fixture("python_demo")
    project_id = metadata["project_id"]
    working = services["manager"].get_working_dir(project_id)
    command = ValidationCommand(
        command_id="bad",
        label="非法命令",
        argv=["powershell", "-Command", "Get-Process"],
        kind="test",
        timeout=10,
    )
    result = execute_command(working, command, services["settings"])
    assert result.status == "error"
    assert "白名单" in (result.error or "")

    command = ValidationCommand(
        command_id="python-ok",
        label="Python 版本",
        argv=[services["settings"].python_executable, "--version"],
        kind="smoke",
        timeout=20,
    )
    result = execute_command(working, command, services["settings"])
    assert result.status == "passed"


def test_test_executor_timeout(services, import_fixture):
    metadata = import_fixture("python_demo")
    working = services["manager"].get_working_dir(metadata["project_id"])
    command = ValidationCommand(
        command_id="sleepy",
        label="超时命令",
        argv=[services["settings"].python_executable, "-c", "import time; time.sleep(10)"],
        kind="test",
        timeout=1,
    )
    result = execute_command(working, command, services["settings"])
    assert result.status == "timeout"
    assert result.duration_ms < 9000


def test_run_tests_rejects_unregistered(services, import_fixture):
    metadata = import_fixture("python_demo")
    context = _context(services, metadata["project_id"])
    registry = ToolRegistry(context).register_defaults()
    result = registry.call("run_tests", {"command_ids": ["not-registered"]})
    assert not result["ok"]
    assert result["error_code"] == "unknown_command"
