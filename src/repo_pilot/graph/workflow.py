"""LangGraph 工作流装配。"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from repo_pilot.config import Settings
from repo_pilot.graph.nodes import WorkflowNodes
from repo_pilot.graph.routing import after_apply, after_approval, after_manifest, after_repair, after_review, after_test
from repo_pilot.graph.state import RepoPilotState


def build_workflow(checkpointer: Any = None, settings: Settings | None = None):
    nodes = WorkflowNodes(settings)
    builder = StateGraph(RepoPilotState)
    builder.add_node("classify_request", nodes.classify_request)
    builder.add_node("load_project_manifest", nodes.load_project_manifest)
    builder.add_node("code_agent_understand", nodes.code_agent_understand)
    builder.add_node("code_agent_bug", nodes.code_agent_bug)
    builder.add_node("repair_agent", nodes.repair_agent)
    builder.add_node("review_patch", nodes.review_patch)
    builder.add_node("approval_gate", nodes.approval_gate)
    builder.add_node("apply_patch", nodes.apply_patch)
    builder.add_node("test_agent", nodes.test_agent)
    builder.add_node("final_report", nodes.final_report)

    builder.add_edge(START, "classify_request")
    builder.add_edge("classify_request", "load_project_manifest")
    builder.add_conditional_edges(
        "load_project_manifest",
        after_manifest,
        {"code_agent_understand": "code_agent_understand", "code_agent_bug": "code_agent_bug", "final_report": "final_report"},
    )
    builder.add_edge("code_agent_understand", "final_report")
    builder.add_edge("code_agent_bug", "repair_agent")
    builder.add_conditional_edges(
        "repair_agent",
        after_repair,
        {"review_patch": "review_patch", "final_report": "final_report"},
    )
    builder.add_conditional_edges(
        "review_patch",
        after_review,
        {"approval_gate": "approval_gate", "repair_agent": "repair_agent", "final_report": "final_report"},
    )
    builder.add_conditional_edges(
        "approval_gate",
        after_approval,
        {"apply_patch": "apply_patch", "repair_agent": "repair_agent", "final_report": "final_report"},
    )
    builder.add_conditional_edges(
        "apply_patch",
        after_apply,
        {"test_agent": "test_agent", "final_report": "final_report"},
    )
    builder.add_conditional_edges(
        "test_agent",
        after_test,
        {"repair_agent": "repair_agent", "final_report": "final_report"},
    )
    builder.add_edge("final_report", END)
    return builder.compile(checkpointer=checkpointer)
