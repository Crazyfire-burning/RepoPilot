"""TestAgent 的 Patch 预审查结果。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReviewResult(BaseModel):
    review_id: str
    run_id: str
    patch_id: str
    decision: Literal["approved", "needs_revision", "rejected"]
    mode: Literal["review_patch", "rule_review"] = "review_patch"
    independent_diagnosis: list[str] = Field(default_factory=list)
    findings: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    required_changes: list[str] = Field(default_factory=list)
    test_plan: list[str] = Field(default_factory=list)
    summary: str = ""
    semantic_review: bool = False
    reviewed_at: str = ""
