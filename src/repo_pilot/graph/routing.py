"""工作流路由：条件边。"""

from __future__ import annotations

from repo_pilot.graph.state import RepoPilotState


def after_manifest(state: RepoPilotState) -> str:
    if state.get("error"):
        return "final_report"
    return "code_agent_understand" if state.get("task_type") == "understand" else "code_agent_bug"


def after_repair(state: RepoPilotState) -> str:
    if state.get("error") or not state.get("repair_plan"):
        return "final_report"
    return "review_patch"


def after_review(state: RepoPilotState) -> str:
    result = state.get("review_result") or {}
    decision = result.get("decision")
    count = int(state.get("review_count") or 0)
    maximum = int(state.get("max_review_rounds") or 2)
    if decision == "approved":
        return "approval_gate"
    if decision == "needs_revision" and count < maximum:
        return "repair_agent"
    return "final_report"


def after_approval(state: RepoPilotState) -> str:
    status = state.get("approval_status")
    revision_count = int(state.get("revision_count") or 0)
    max_revisions = int(state.get("max_revisions") or 5)
    if status == "approved":
        return "apply_patch"
    if status == "revision_requested" and revision_count < max_revisions:
        return "repair_agent"
    return "final_report"


def after_apply(state: RepoPilotState) -> str:
    if state.get("approval_status") == "applied" and state.get("application"):
        return "test_agent"
    return "final_report"


def after_test(state: RepoPilotState) -> str:
    reports = state.get("validation_reports") or []
    if not reports:
        return "final_report"
    status = reports[-1].get("status")
    retry_count = int(state.get("retry_count") or 0)
    max_rounds = int(state.get("max_repair_rounds") or 2)
    if status == "failed" and retry_count < max_rounds:
        return "repair_agent"
    return "final_report"
