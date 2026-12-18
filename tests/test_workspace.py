"""Workspace：导入、隔离、路径安全与重置。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from repo_pilot.config import Settings
from repo_pilot.utils.paths import PathSecurityError, normalize_rel_path, safe_join
from repo_pilot.workspace.file_access import FileAccess
from repo_pilot.workspace.importer import (
    ImportLimitError,
    InvalidSourceError,
    build_copy_plan,
    import_local_directory,
)
from repo_pilot.workspace.manager import WorkspaceManager


def test_import_copy_and_isolation(services):
    project = services["project"].import_local_directory(str(Path(__file__).parent / "fixtures" / "python_demo"), "python-demo")
    project_id = project["project_id"]
    manager: WorkspaceManager = services["manager"]
    source = manager.get_source_dir(project_id)
    working = manager.get_working_dir(project_id)
    assert (source / "app.py").read_text(encoding="utf-8") == (working / "app.py").read_text(encoding="utf-8")

    working_file = working / "app.py"
    working_file.write_text("changed", encoding="utf-8")
    assert (source / "app.py").read_text(encoding="utf-8") != "changed"
    assert "app.py" in manager.changed_files(project_id)
    assert "app.py" in manager.working_diff(project_id)

    manager.reset_working_copy(project_id)
    assert (working / "app.py").read_text(encoding="utf-8") == (source / "app.py").read_text(encoding="utf-8")
    assert manager.changed_files(project_id) == []


def test_import_ignores_vcs_and_build_dirs(isolated_workspace, tmp_path):
    source = tmp_path / "source"
    (source / "src").mkdir(parents=True)
    (source / "src" / "app.py").write_text("print('ok')\n", encoding="utf-8")
    (source / ".git").mkdir()
    (source / ".git" / "config").write_text("secret", encoding="utf-8")
    (source / "node_modules" / "pkg").mkdir(parents=True)
    (source / "node_modules" / "pkg" / "index.js").write_text("x", encoding="utf-8")
    (source / "__pycache__").mkdir()
    (source / "__pycache__" / "a.pyc").write_text("x", encoding="utf-8")
    (source / "dist").mkdir()
    (source / "dist" / "bundle.js").write_text("x", encoding="utf-8")

    manager = WorkspaceManager()
    metadata = manager.import_local_directory(str(source), "filtered")
    root = manager.get_project_root(metadata["project_id"])
    files = {
        path.relative_to(root / "source").as_posix()
        for path in (root / "source").rglob("*")
        if path.is_file()
    }
    assert files == {"src/app.py"}


def test_path_traversal_rejected(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "ok.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    access = FileAccess(root, read_only=True)
    for bad in ("../secret.txt", "a/../../secret.txt", "C:/Windows/win.ini", "/etc/passwd", "..\\secret.txt"):
        with pytest.raises(PathSecurityError):
            access.read_text(bad)
    assert access.read_text("ok.txt") == "ok"


def test_safe_join_symlink_escape(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret", encoding="utf-8")
    link = root / "link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("当前环境不支持创建符号链接")
    with pytest.raises(PathSecurityError):
        safe_join(root, "link/secret.txt", must_exist=True)


def test_symlink_skipped_on_import(isolated_workspace, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "real.py").write_text("print(1)\n", encoding="utf-8")
    outside = tmp_path / "outside.py"
    outside.write_text("secret", encoding="utf-8")
    try:
        (source / "link.py").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("当前环境不支持创建符号链接")
    plan = build_copy_plan(source, Settings(workspace_root=isolated_workspace / "ws"))
    assert [rel for rel, _ in plan.files] == ["real.py"]
    assert plan.symlinks == 1


def test_import_limits(isolated_workspace, tmp_path):
    source = tmp_path / "many"
    source.mkdir()
    for index in range(6):
        (source / f"f{index}.py").write_text("x = 1\n", encoding="utf-8")
    settings = Settings(workspace_root=isolated_workspace / "ws2", max_files=3)
    with pytest.raises(ImportLimitError):
        build_copy_plan(source, settings)


def test_import_rejects_workspace_inside_source(isolated_workspace):
    with pytest.raises(InvalidSourceError):
        build_copy_plan(isolated_workspace, Settings(workspace_root=isolated_workspace / "workspace"))


def test_upload_traversal_and_files(isolated_workspace, tmp_path):
    class FakeUpload:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getbuffer(self):
            return self._data

    destination = tmp_path / "uploaded" / "source"
    destination.parent.mkdir(parents=True)
    from repo_pilot.workspace.importer import import_uploaded_directory

    files = [
        FakeUpload("../evil.py", b"evil"),
        FakeUpload("src/app.py", b"print(1)\n"),
        FakeUpload("src/app.py", b"duplicate"),
    ]
    outcome = import_uploaded_directory(files, destination, Settings(workspace_root=isolated_workspace / "ws3"))
    assert outcome.file_count == 1
    assert (destination / "src" / "app.py").exists()
    assert not (destination.parent / "evil.py").exists()
    assert any("拒绝非法上传路径" in warning for warning in outcome.warnings)


def test_import_assigns_numbered_unique_names(services):
    class Upload:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getbuffer(self):
            return self._data

    def uploaded():
        return [Upload("main.py", b"print('ok')\n")]

    first = services["project"].import_uploaded_directory(uploaded())
    second = services["project"].import_uploaded_directory(uploaded())
    third = services["project"].import_uploaded_directory(uploaded())
    assert [item["name"] for item in (first, second, third)] == ["上传项目", "上传项目（1）", "上传项目（2）"]
    assert services["project"].unique_project_name("上传项目") == "上传项目（3）"


def test_normalize_rel_path():
    assert normalize_rel_path("src/app.py") == "src/app.py"
    assert normalize_rel_path("./src//app.py") == "src/app.py"
    for bad in ("", ".", "..", "../x", "/abs", "C:\\x", "a/../../b"):
        with pytest.raises(PathSecurityError):
            normalize_rel_path(bad)


def test_import_empty_directory(services, tmp_path):
    source = tmp_path / "empty_project"
    source.mkdir()
    metadata = services["project"].import_local_directory(str(source), "empty")
    assert metadata["file_count"] == 0
    assert metadata["index_status"] == "ready"
    assert services["project"].get_summary(metadata["project_id"])["file_count"] == 0


def test_list_reset_delete(services, import_fixture, isolated_workspace):
    first = import_fixture("python_demo")
    second = import_fixture("js_demo")
    project_ids = {item["project_id"] for item in services["project"].list_projects()}
    assert {first["project_id"], second["project_id"]} <= project_ids

    services["manager"].get_working_dir(first["project_id"]).joinpath("app.py").write_text("x", encoding="utf-8")
    services["project"].delete_project(first["project_id"])
    assert first["project_id"] not in {item["project_id"] for item in services["project"].list_projects()}
    assert not services["manager"].get_project_root(first["project_id"]).exists()
