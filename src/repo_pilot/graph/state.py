"""LangGraph 共享状态。"""

from __future__ import annotations

from typing import Any, TypedDict


class RepoPilotState(TypedDict, total=False):
    project_id: str
    run_id: str
    user_request: str
    task_type: str
    plan: list[dict[str, Any]]
    project_name: str
    project_summary: dict[str, Any]
    mode: str
    use_mcp: bool
    max_repair_rounds: int
    max_revisions: int
    max_review_rounds: int
    runtime_diagnostics: dict[str, Any] | None
    evidence: list[dict[str, Any]]
    issues: list[dict[str, Any]]
    issue: dict[str, Any] | None
    tool_trace: list[dict[str, Any]]
    notes: list[str]
    answer: str
    repair_plan: dict[str, Any] | None
    patch_id: str | None
    patch_path: str | None
    patch_hash: str | None
    review_result: dict[str, Any] | None
    review_feedback: dict[str, Any] | None
    review_count: int
    approval_status: str
    approval_comment: str | None
    application: dict[str, Any] | None
    validation_reports: list[dict[str, Any]]
    validation_failure: dict[str, Any] | None
    retry_count: int
    revision_count: int
    attempted_rules: list[str]
    final_report: dict[str, Any] | None
    error: str | None
