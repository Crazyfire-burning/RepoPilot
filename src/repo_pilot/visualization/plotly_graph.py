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
FUNCTION_PALETTE = [
    "#2F6F5E", "#3D6FA8", "#9A5B2E", "#7B5EA7", "#B2492F", "#4F7D46",
    "#8A5A13", "#3F7F8F", "#A2557D", "#5E6B8A", "#6B7F3A", "#8B4E3C",
]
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
    """按 contains 父子关系递归计算树状布局；imports 不参与坐标。"""
    by_id = {node.id: node for node in graph.nodes}
    children: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        if edge.relation == "contains" and edge.source in by_id and edge.target in by_id:
            children[edge.source].append(edge.target)
    roots = [node.id for node in graph.nodes if node.kind == "project"]
    if not roots:
        roots = [node.id for node in graph.nodes if node.parent_id is None or node.parent_id not in by_id]
    positions: dict[str, tuple[float, float]] = {}
    next_leaf = 0

    def stable_order(node_id: str):
        node = by_id[node_id]
        return (0 if node.kind == "directory" else 1, node.file_path or node.label)

    def layout(node_id: str, depth: int) -> tuple[float, float]:
        nonlocal next_leaf
        if node_id in positions:
            y = positions[node_id][1]
            return y, y
        ordered = sorted(dict.fromkeys(children.get(node_id, [])), key=stable_order)
        if not ordered:
            y = float(next_leaf)
            next_leaf += 1
            positions[node_id] = (depth * 2.4, y)
            return y, y
        ranges = [layout(child, depth + 1) for child in ordered]
        low = min(item[0] for item in ranges)
        high = max(item[1] for item in ranges)
        y = (low + high) / 2
        positions[node_id] = (depth * 2.4, y)
        return low, high

    for root in roots:
        layout(root, 0)
    for node in graph.nodes:
        if node.id not in positions:
            positions[node.id] = (max(0, (node.file_path or "").count("/")) * 2.4, float(next_leaf))
            next_leaf += 1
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


def build_graph_figure(graph: GraphView, selected_node_id: str | None = None, highlight_ids: set[str] | None = None) -> go.Figure:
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
        dash = "dot" if edge.relation == "imports" else "solid"
        fig.add_trace(
            go.Scatter(
                x=[source[0], target[0]],
                y=[source[1], target[1]],
                mode="lines",
                line={"color": color, "width": 1.4 if edge.relation == "calls" else 1, "dash": dash},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        if graph.view != "architecture" and edge.relation != "imports":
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
        if kind in {"function", "method", "class"}:
            continue
        nodes = [node for node in graph.nodes if node.kind == kind]
        if not nodes:
            continue
        x = [positions.get(node.id, (0, 0))[0] for node in nodes]
        y = [positions.get(node.id, (0, 0))[1] for node in nodes]
        def display_label(node: GraphNode) -> str:
            if node.kind == "directory":
                return (node.file_path or node.label).split("/")[-1][:18]
            if node.kind in {"function", "method"} and node.qualified_name:
                return node.qualified_name[:28]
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
                        "color": ["#B2492F" if node.id == selected_node_id else "#C9A45C" if node.id in (highlight_ids or set()) else "#F6F7F1" for node in nodes],
                        "width": [3 if node.id == selected_node_id else 2 if node.id in (highlight_ids or set()) else 1 for node in nodes],
                    },
                },
                selected={"marker": {"opacity": 1}},
                unselected={"marker": {"opacity": 1}},
                customdata=[[node.id, node.kind, node.file_path or "", node.start_line or "", node.label] for node in nodes],
                hovertemplate="<b>%{customdata[4]}</b><br>%{customdata[1]} · %{customdata[2]}:%{customdata[3]}<extra></extra>",
                name=kind,
                showlegend=True,
            )
        )

    identity_nodes = [node for node in graph.nodes if node.kind in {"function", "method", "class"}]
    if identity_nodes:
        x = [positions.get(node.id, (0, 0))[0] for node in identity_nodes]
        y = [positions.get(node.id, (0, 0))[1] for node in identity_nodes]
        text = [
            (node.qualified_name or node.label)[:32]
            for node in identity_nodes
        ]
        fig.add_trace(
            go.Scatter(
                x=x,
                y=y,
                mode="markers+text",
                text=text,
                textposition="top center",
                textfont={
                    "family": "Segoe UI, system-ui, sans-serif",
                    "size": 8 if len(graph.nodes) > 40 else 10,
                    "color": "#1B211D",
                },
                marker={
                    "size": [20 if node.id == selected_node_id else 14 for node in identity_nodes],
                    "color": [
                        FUNCTION_PALETTE[index % len(FUNCTION_PALETTE)]
                        for index in range(len(identity_nodes))
                    ],
                    "line": {
                        "color": [
                            "#B2492F"
                            if node.id == selected_node_id
                            else "#C9A45C"
                            if node.id in (highlight_ids or set())
                            else "#F6F7F1"
                            for node in identity_nodes
                        ],
                        "width": [
                            3
                            if node.id == selected_node_id
                            else 2
                            if node.id in (highlight_ids or set())
                            else 1
                            for node in identity_nodes
                        ],
                    },
                },
                selected={"marker": {"opacity": 1}},
                unselected={"marker": {"opacity": 1}},
                customdata=[
                    [node.id, node.kind, node.file_path or "", node.start_line or "", node.label]
                    for node in identity_nodes
                ],
                hovertemplate="<b>%{customdata[4]}</b><br>%{customdata[1]} · %{customdata[2]}:%{customdata[3]}<extra></extra>",
                name="函数 / 类（颜色区分节点）",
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
        height=530,
        showlegend=True,
        clickmode="event+select",
    )
    if selected_node_id and selected_node_id in positions:
        px, py = positions[selected_node_id]
        fig.update_xaxes(range=[px - 3.2, px + 3.2])
        fig.update_yaxes(range=[py - 4.0, py + 4.0])
    return fig
