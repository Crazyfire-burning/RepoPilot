"""Plotly 关系图渲染。页面只负责取数据，不在这里读 Workspace 或调用 LLM。"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import plotly.graph_objects as go

from repo_pilot.schemas.graph import GraphEdge, GraphNode, GraphView

NODE_COLORS = {
    "project": "#1B211D",
    "directory": "#5D675F",
    "file": "#1E4D3B",
    "function": "#1E4D3B",
    "method": "#2E6B55",
    "class": "#8A5A13",
    "parameter": "#C9A45C",
    "variable": "#AEB8A9",
    "return": "#B2492F",
}
RELATION_COLORS = {
    "contains": "#C6CDC1",
    "imports": "#5D675F",
    "calls": "#1E4D3B",
    "passes_argument": "#C9A45C",
    "returns": "#B2492F",
    "depends_on": "#8A5A13",
    "uses": "#AEB8A9",
    "defines": "#5D675F",
    "returns_local": "#B2492F",
}


def _architecture_positions(graph: GraphView) -> dict[str, tuple[float, float]]:
    positions: dict[str, tuple[float, float]] = {}
    project = next((node for node in graph.nodes if node.kind == "project"), None)
    directories = sorted([node for node in graph.nodes if node.kind == "directory"], key=lambda item: item.file_path or "")
    files = sorted([node for node in graph.nodes if node.kind == "file"], key=lambda item: item.file_path or "")
    if project:
        positions[project.id] = (0, 0)
    for index, node in enumerate(directories):
        positions[node.id] = (1.2, (index - (len(directories) - 1) / 2) * 1.1)
    columns = 6
    for index, node in enumerate(files):
        positions[node.id] = (3.0 + (index % columns) * 1.15, (index // columns) * 1.3 - (max(0, len(files) // columns)) * 0.58)
    return positions


def _call_positions(graph: GraphView) -> dict[str, tuple[float, float]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        adjacency[edge.source].add(edge.target)
    depths: dict[str, int] = {}
    queue = [graph.focus_id] if graph.focus_id else [node.id for node in graph.nodes[:1]]
    for item in queue:
        depths[item] = 0
    while queue:
        node = queue.pop(0)
        for neighbor in adjacency.get(node, set()):
            if neighbor not in depths:
                depths[neighbor] = depths[node] + 1
                queue.append(neighbor)
    groups: dict[int, list[GraphNode]] = defaultdict(list)
    for node in graph.nodes:
        groups[depths.get(node.id, 0)].append(node)
    positions: dict[str, tuple[float, float]] = {}
    for depth, nodes in groups.items():
        nodes.sort(key=lambda item: item.label)
        for index, node in enumerate(nodes):
            positions[node.id] = (depth * 3.0, (index - (len(nodes) - 1) / 2) * 1.4)
    return positions


def _dataflow_positions(graph: GraphView) -> dict[str, tuple[float, float]]:
    order = {"function": 0, "parameter": 1, "variable": 2, "return": 3}
    groups: dict[int, list[GraphNode]] = defaultdict(list)
    for node in graph.nodes:
        groups[order.get(node.kind, 2)].append(node)
    positions: dict[str, tuple[float, float]] = {}
    for depth, nodes in groups.items():
        nodes.sort(key=lambda item: (item.start_line or 0, item.label))
        for index, node in enumerate(nodes):
            positions[node.id] = (depth * 2.8, (index - (len(nodes) - 1) / 2) * 1.15)
    return positions


def build_graph_figure(graph: GraphView, selected_node_id: str | None = None) -> go.Figure:
    if graph.view == "architecture":
        positions = _architecture_positions(graph)
    elif graph.view == "call":
        positions = _call_positions(graph)
    else:
        positions = _dataflow_positions(graph)

    fig = go.Figure()
    for edge in graph.edges:
        source = positions.get(edge.source)
        target = positions.get(edge.target)
        if source is None or target is None:
            continue
        color = RELATION_COLORS.get(edge.relation, "#AEB8A9")
        fig.add_trace(
            go.Scatter(
                x=[source[0], target[0]],
                y=[source[1], target[1]],
                mode="lines",
                line={"color": color, "width": 1.4 if edge.relation == "calls" else 1},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        if len(graph.edges) <= 120:
            fig.add_annotation(
                x=target[0],
                y=target[1],
                ax=source[0],
                ay=source[1],
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                text="",
                showarrow=True,
                arrowhead=2,
                arrowsize=0.8,
                arrowwidth=1,
                arrowcolor=color,
                opacity=0.65,
            )

    for kind, color in NODE_COLORS.items():
        nodes = [node for node in graph.nodes if node.kind == kind]
        if not nodes:
            continue
        x = [positions.get(node.id, (0, 0))[0] for node in nodes]
        y = [positions.get(node.id, (0, 0))[1] for node in nodes]
        def display_label(node: GraphNode) -> str:
            if node.kind == "directory":
                return (node.file_path or node.label).split("/")[-1][:18]
            return node.label[:18]

        text = [display_label(node) for node in nodes]
        fig.add_trace(
            go.Scatter(
                x=x,
                y=y,
                mode="markers+text",
                text=text,
                textposition="top center",
                textfont={"family": "Segoe UI, system-ui, sans-serif", "size": 8 if len(graph.nodes) > 40 else 10, "color": "#1B211D"},
                marker={
                    "size": [20 if node.id == selected_node_id else 14 for node in nodes],
                    "color": color,
                    "line": {
                        "color": ["#B2492F" if node.id == selected_node_id else "#F6F7F1" for node in nodes],
                        "width": [2 if node.id == selected_node_id else 1 for node in nodes],
                    },
                },
                customdata=[[node.id, node.kind, node.file_path or "", node.start_line or "", node.label] for node in nodes],
                hovertemplate="<b>%{customdata[4]}</b><br>%{customdata[1]} · %{customdata[2]}:%{customdata[3]}<extra></extra>",
                name=kind,
                showlegend=True,
            )
        )

    fig.update_layout(
        margin={"l": 20, "r": 20, "t": 30, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, system-ui, sans-serif", "color": "#1B211D"},
        hoverlabel={"bgcolor": "#F6F7F1", "font": {"color": "#1B211D", "family": "Segoe UI"}},
        xaxis={"visible": False, "fixedrange": False},
        yaxis={"visible": False, "fixedrange": False},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "font": {"size": 10}},
        dragmode="pan",
        height=min(1800, max(650, 180 + (sum(1 for node in graph.nodes if node.kind == "file") // 6 + 1) * 52)) if graph.view == "architecture" else (720 if len(graph.nodes) > 40 else 600),
        showlegend=True,
        clickmode="event+select",
    )
    return fig
