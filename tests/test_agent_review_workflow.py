"""TestAgent 预审查与审批边界。"""

from __future__ import annotations

from repo_pilot.schemas.review import ReviewResult
from repo_pilot.utils.hashing import new_id


def test_review_rejection_stops_before_approval(services, import_demo, monkeypatch):
    metadata = import_demo("python_inventory_bug", "审查拒绝")
    from repo_pilot.agents.test_agent import TestAgent

    def reject(self, context, plan, issue, evidence, *, user_request=""):
        return ReviewResult(
            review_id=new_id("review-", 8),
            run_id=context.run_id or "",
            patch_id=plan.plan_id,
            decision="rejected",
            mode="rule_review",
            findings=["测试注入的审查拒绝"],
            summary="测试：Patch 与问题不匹配，拒绝进入审批。",
            semantic_review=False,
        )

    monkeypatch.setattr(TestAgent, "review_patch", reject)
    result = services["task"].start_run(metadata["project_id"], "修复 calculate_total", "bug_fix")
    assert not result["awaiting_approval"]
    assert result["task"]["status"] in {"failed", "completed"}
    assert result["state"]["review_result"]["decision"] == "rejected"
    assert result["state"]["final_report"]["outcome"] == "review_rejected"
