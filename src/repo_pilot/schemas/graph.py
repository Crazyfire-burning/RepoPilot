"""图谱数据模型：节点、边、视图与详情。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    label: str
    kind: str
    file_path: str | None = None
    start_line: int | None = None
    end_line: int | None = None
    parent_id: str | None = None
    language: str | None = None
    qualified_name: str | None = None
    signature: str | None = None
    docstring: str | None = None
    scope_symbol_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: str
    file_path: str | None = None
    line: int | None = None
    evidence: str | None = None
    resolution: Literal["resolved", "partial", "ambiguous", "unresolved"] = "resolved"
    confidence: str = "high"
    evidence_id: str | None = None


class GraphView(BaseModel):
    project_id: str
    view: Literal["architecture", "call", "dataflow"]
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    focus_id: str | None = None
    truncated: bool = False

    @property
    def node_map(self) -> dict[str, GraphNode]:
        return {node.id: node for node in self.nodes}

    @property
    def edge_map(self) -> dict[str, GraphEdge]:
        return {edge.id: edge for edge in self.edges}


class GraphNodeDetail(GraphNode):
    source: str = ""
    callers: list[dict[str, Any]] = Field(default_factory=list)
    callees: list[dict[str, Any]] = Field(default_factory=list)
    incoming: list[GraphEdge] = Field(default_factory=list)
    outgoing: list[GraphEdge] = Field(default_factory=list)
    summary: str = ""


class GraphEdgeDetail(GraphEdge):
    source_node: GraphNode | None = None
    target_node: GraphNode | None = None
    static_analysis_note: str = ""


class ExecutionFlow(BaseModel):
    flow_id: str
    label: str
    entry_kind: str
    entry_path: str
    entry_line: int | None = None
    entry_symbol_id: str | None = None
    entry_expression: str | None = None
    confidence: float = 0.0
    resolution: str = "resolved"
    description: str = ""
    evidence: str = ""
    warnings: list[str] = Field(default_factory=list)
