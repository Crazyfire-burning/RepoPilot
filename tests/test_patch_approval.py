"""Patch 生成、审批状态机与 hash 防覆盖测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from repo_pilot.patching.engine import (
    FileEdit,
    PatchError,
    StalePatchError,
    apply_unified_diff,
    build_plan,
    make_file_diff,
    write_plan,
)
from repo_pilot.services.approval_service import ApprovalError
from repo_pilot.utils.hashing import hash_text
from repo_pilot.utils.paths import PathSecurityError


def _make_plan(services, project_id: str, run_id: str, *, target: str = "inventory/service.py"):
    manager = services["manager"]
    working = manager.working_access(project_id)
    original = working.read_text(target)
    fixed = original.replace("range(len(items) + 1)", "range(len(items))")
    plan = build_plan(
        working,
        run_id=run_id,
        issue_id="issue-test",
        edits=[FileEdit(path=target, new_content=fixed, explanation="修正越界循环")],
        root_cause="range(len(items) + 1) 越界",
        approach="改为 range(len(items))",
        risks=["边界语义变化"],
        test_plan=["运行 pytest"],
    )
    write_plan(manager.get_run_dir(project_id, run_id), plan)
    return plan, original, fixed


def test_diff_roundtrip(tmp_path):
    old = "line1\nline2\nline3\n"
    new = "line1\nchanged\nline3\nline4\n"
    diff, additions, deletions, applied = make_file_diff("a.txt", old, new)
    assert additions == 2 and deletions == 1
    assert apply_unified_diff(old, diff) == new
    assert applied == new

    no_trailing = "a\nb"
    changed = "a\nc"
    diff2, _, _, applied2 = make_file_diff("b.txt", no_trailing, changed)
    assert apply_unified_diff(no_trailing, diff2) == changed
    assert applied2 == changed


def test_reject_does_not_modify_working(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    project_id = metadata["project_id"]
    run_id = "run-reject01"
    services["manager"].create_run_dir(project_id, run_id)
    plan, original, _fixed = _make_plan(services, project_id, run_id)
    services["approval"].request_approval(project_id, run_id, plan)
    record = services["approval"].record_decision(project_id, run_id, "reject", "先不改")
    assert record.status == "rejected"

    working_file = services["manager"].get_working_dir(project_id) / "inventory" / "service.py"
    assert working_file.read_text(encoding="utf-8") == original
    with pytest.raises(ApprovalError):
        services["approval"].apply(project_id, run_id)


def test_approve_and_apply_only_working(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    project_id = metadata["project_id"]
    run_id = "run-approve01"
    services["manager"].create_run_dir(project_id, run_id)
    plan, original, fixed = _make_plan(services, project_id, run_id)
    services["approval"].request_approval(project_id, run_id, plan)
    services["approval"].record_decision(project_id, run_id, "approve", "同意")
    application = services["approval"].apply(project_id, run_id)

    working = services["manager"].working_access(project_id)
    source = services["manager"].source_access(project_id)
    assert working.read_text("inventory/service.py") == fixed
    assert source.read_text("inventory/service.py") == original
    assert application.files == ["inventory/service.py"]
    assert application.result_hashes["inventory/service.py"] == hash_text(fixed)

    again = services["approval"].apply(project_id, run_id)
    assert again.idempotent_skip
    assert working.read_text("inventory/service.py") == fixed


def test_stale_target_hash_blocks_apply(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    project_id = metadata["project_id"]
    run_id = "run-stale001"
    services["manager"].create_run_dir(project_id, run_id)
    plan, original, _fixed = _make_plan(services, project_id, run_id)
    services["approval"].request_approval(project_id, run_id, plan)
    services["approval"].record_decision(project_id, run_id, "approve", "同意")

    working_file = services["manager"].get_working_dir(project_id) / "inventory" / "service.py"
    working_file.write_text(original + "\n# manual change\n", encoding="utf-8")
    with pytest.raises(StalePatchError):
        services["approval"].apply(project_id, run_id)
    assert "manual change" in working_file.read_text(encoding="utf-8")
    record = services["approval"].get_approval(project_id, run_id)
    assert record is not None and record.status == "stale"


def test_patch_hash_tamper_rejected(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    project_id = metadata["project_id"]
    run_id = "run-tamper01"
    services["manager"].create_run_dir(project_id, run_id)
    plan, _original, _fixed = _make_plan(services, project_id, run_id)
    plan.diff = plan.diff.replace("range(len(items))", "range(len(items) + 3)", 1)
    write_plan(services["manager"].get_run_dir(project_id, run_id), plan)
    services["approval"].request_approval(project_id, run_id, plan)
    services["approval"].record_decision(project_id, run_id, "approve", "同意")
    with pytest.raises(Exception) as error:
        services["approval"].apply(project_id, run_id)
    assert "hash" in str(error.value).lower()


def test_patch_rejects_path_escape(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    project_id = metadata["project_id"]
    manager = services["manager"]
    working = manager.working_access(project_id)
    with pytest.raises(PathSecurityError):
        build_plan(
            working,
            run_id="run-escape1",
            issue_id="issue",
            edits=[FileEdit(path="../outside.py", new_content="x")],
            root_cause="x",
            approach="x",
        )


def test_patch_requires_existing_file(services, import_demo):
    metadata = import_demo("python_inventory_bug", "inventory")
    working = services["manager"].working_access(metadata["project_id"])
    with pytest.raises(PatchError):
        build_plan(
            working,
            run_id="run-missing1",
            issue_id="issue",
            edits=[FileEdit(path="inventory/nope.py", new_content="x")],
            root_cause="x",
            approach="x",
        )
