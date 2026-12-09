'LangGraph 工作流装配。'
from __future__ import annotations
from typing import Any
from langgraph.graph import END,START,StateGraph
from repo_pilot.config import Settings
from repo_pilot.graph.nodes import WorkflowNodes
from repo_pilot.graph.routing import after_apply,after_approval,after_manifest,after_repair,after_test
from repo_pilot.graph.state import RepoPilotState
def build_workflow(checkpointer:Any=None,settings:Settings|None=None):I='code_agent_bug';H='code_agent_understand';G='load_project_manifest';F='classify_request';E='test_agent';D='apply_patch';C='approval_gate';B='repair_agent';A='final_report';nodes=WorkflowNodes(settings);builder=StateGraph(RepoPilotState);builder.add_node(F,nodes.classify_request);builder.add_node(G,nodes.load_project_manifest);builder.add_node(H,nodes.code_agent_understand);builder.add_node(I,nodes.code_agent_bug);builder.add_node(B,nodes.repair_agent);builder.add_node(C,nodes.approval_gate);builder.add_node(D,nodes.apply_patch);builder.add_node(E,nodes.test_agent);builder.add_node(A,nodes.final_report);builder.add_edge(START,F);builder.add_edge(F,G);builder.add_conditional_edges(G,after_manifest,{'understand':H,'bug_fix':I,A:A});builder.add_edge(H,A);builder.add_edge(I,B);builder.add_conditional_edges(B,after_repair,{C:C,A:A});builder.add_conditional_edges(C,after_approval,{D:D,B:B,A:A});builder.add_conditional_edges(D,after_apply,{E:E,A:A});builder.add_conditional_edges(E,after_test,{B:B,A:A});builder.add_edge(A,END);return builder.compile(checkpointer=checkpointer)