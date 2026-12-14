"""GraphService：项目架构图、Python 调用图、数据流图与节点/边详情。"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from repo_pilot.config import Settings, get_settings
from repo_pilot.indexing.index_builder import IndexBundle, load_index
from repo_pilot.indexing.python_call_analyzer import PythonCallAnalyzer
from repo_pilot.indexing.python_dataflow_analyzer import PythonDataflowAnalyzer
from repo_pilot.schemas.dataflow import CallSiteRecord, DataFlowFact, FunctionInfo, PythonAnalysis
from repo_pilot.schemas.graph import GraphEdge, GraphEdgeDetail, GraphNode, GraphNodeDetail, GraphView
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata


def _edge_id(*parts: Any) -> str:
    raw = "|".join(str(part) for part in parts)
    return "edge:" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


class GraphService:
    def __init__(self, settings: Settings | None = None, manager: WorkspaceManager | None = None):
        self.settings = settings or get_settings()
        self.manager = manager or WorkspaceManager(self.settings)
        self._analysis_cache: dict[tuple[str, str], PythonAnalysis] = {}
        self._graph_cache: dict[tuple[str, str, str], GraphView] = {}

    def _bundle(self, project_id: str) -> IndexBundle:
        return load_index(project_id, self.settings)

    def _python_files(self, bundle: IndexBundle) -> dict[str, str]:
        working = self.manager.working_access(bundle.project_id)
        files: dict[str, str] = {}
        for record in bundle.files:
            if record.is_binary or not record.path.endswith(".py"):
                continue
            try:
                files[record.path] = working.read_text(record.path)
            except (OSError, ValueError):
                continue
        return files

    def _analysis(self, project_id: str, bundle: IndexBundle) -> PythonAnalysis:
        key = (project_id, bundle.manifest.cache_token or bundle.manifest.indexed_at)
        if key not in self._analysis_cache:
            files = self._python_files(bundle)
            analysis = PythonCallAnalyzer().analyze(files, bundle.symbols, bundle.imports)
            analysis.facts = PythonDataflowAnalyzer().analyze(files, analysis.functions)
            self._analysis_cache[key] = analysis
        return self._analysis_cache[key]

    def get_functions(self, project_id: str) -> list[dict[str, Any]]:
        bundle = self._bundle(project_id)
        analysis = self._analysis(project_id, bundle)
        return [
            {
                "id": f"symbol:{item.symbol_id}",
                "label": item.qualified_name,
                "name": item.name,
                "class_name": item.class_name,
                "file_path": item.file_path,
                "start_line": item.start_line,
                "signature": item.signature,
            }
            for item in analysis.functions
        ]

    def get_entrypoints(self, project_id: str) -> list[dict[str, Any]]:
        bundle = self._bundle(project_id)
        analysis = self._analysis(project_id, bundle)
        pairs = self._entrypoint_pairs(bundle, analysis)
        production = [(entry, item) for entry, item in pairs if not item.file_path.startswith("tests/") and "/tests/" not in item.file_path]
        if production:
            pairs = production
        results: list[dict[str, Any]] = []
        seen: set[str] = set()
        for entry, function in pairs:
            if function.symbol_id in seen:
                continue
            seen.add(function.symbol_id)
            results.append({'id': f'symbol:{function.symbol_id}', 'label': function.qualified_name, 'file_path': function.file_path, 'line': function.start_line, 'entry_name': entry.name, 'rule': entry.rule, 'confidence': entry.confidence})
        return results

    def _entrypoint_pairs(self, bundle: IndexBundle, analysis: PythonAnalysis) -> list[tuple[Any, FunctionInfo]]:
        pairs: list[tuple[Any, FunctionInfo]] = []
        for entry in bundle.entrypoints:
            candidates = [item for item in analysis.functions if item.file_path == entry.path]
            if not candidates:
                continue
            name = (entry.name or '').split('.')[-1].lower()
            exact = [item for item in candidates if item.name.lower() == name]
            chosen = exact[0] if exact else None
            if chosen is None and entry.line:
                near = [item for item in candidates if abs(item.start_line - entry.line) <= 2]
                chosen = near[0] if near else None
            if chosen is None:
                chosen = candidates[0]
            pairs.append((entry, chosen))
        return pairs

    def get_architecture_graph(self, project_id: str, depth: int = 2) -> GraphView:
        bundle = self._bundle(project_id)
        cache_key = (project_id, "architecture", f"{depth}:{bundle.manifest.cache_token or bundle.manifest.indexed_at}")
        if cache_key in self._graph_cache:
            return self._graph_cache[cache_key]
        try:
            metadata = read_project_metadata(self.manager.get_project_root(project_id))
            name = metadata.name
        except Exception:
            name = project_id
        project_node = GraphNode(id=f"project:{project_id}", label=name, kind="project", language=None)
        nodes: list[GraphNode] = [project_node]
        edges: list[GraphEdge] = []
        warnings: list[str] = []
        files = [record for record in bundle.files if not record.is_binary]
        dirs: dict[str, GraphNode] = {}
        for record in files:
            parts = record.path.split("/")
            for index in range(1, len(parts)):
                if depth <= 1 and index > 1:
                    break
                path = "/".join(parts[:index])
                if path in dirs:
                    continue
                label = parts[index - 1]
                if any(existing.label == label for existing in dirs.values()):
                    label = path
                node = GraphNode(id=f"dir:{path}", label=label, kind="directory", file_path=path, parent_id=f"dir:{'/'.join(parts[:index - 1])}" if index > 1 else project_node.id)
                dirs[path] = node
                nodes.append(node)
            if depth <= 1 and len(parts) > 1:
                continue
            nodes.append(
                GraphNode(
                    id=f"file:{record.path}",
                    label=parts[-1],
                    kind="file",
                    file_path=record.path,
                    language=record.language,
                    parent_id=f"dir:{'/'.join(parts[:-1])}" if len(parts) > 1 else project_node.id,
                    start_line=1,
                    end_line=max(1, record.lines),
                    metadata={"size_bytes": record.size_bytes, "language": record.language},
                )
            )
        for node in dirs.values():
            edges.append(GraphEdge(id=_edge_id("contains", node.parent_id, node.id), source=node.parent_id or project_node.id, target=node.id, relation="contains", file_path=node.file_path, resolution="resolved", confidence="high"))
        for node in nodes:
            if node.kind == "file":
                edges.append(GraphEdge(id=_edge_id("contains", node.parent_id, node.id), source=node.parent_id or project_node.id, target=node.id, relation="contains", file_path=node.file_path, resolution="resolved", confidence="high"))
        node_ids = {node.id for node in nodes}
        for record in bundle.imports:
            if not record.resolved_path or not record.source_file:
                continue
            source = f"file:{record.source_file}"
            target = f"file:{record.resolved_path}"
            if source not in node_ids or target not in node_ids or source == target:
                continue
            edges.append(
                GraphEdge(
                    id=_edge_id("imports", source, target, record.line),
                    source=source,
                    target=target,
                    relation="imports",
                    file_path=record.source_file,
                    line=record.line,
                    evidence=record.raw[:300],
                    resolution="resolved",
                    confidence="high",
                )
            )
        if len(nodes) > 800:
            nodes = nodes[:800]
            node_ids = {node.id for node in nodes}
            edges = [edge for edge in edges if edge.source in node_ids and edge.target in node_ids]
            warnings.append("图谱节点超过 800 个，已截断；请通过搜索或缩小项目范围。")
        graph = GraphView(project_id=project_id, view="architecture", nodes=nodes, edges=edges, warnings=warnings, focus_id=project_node.id, truncated=bool(warnings))
        self._graph_cache[cache_key] = graph
        return graph

    def get_call_graph(self, project_id: str, focus_symbol_id: str | None = None, direction: str = "both", depth: int = 1) -> GraphView:
        bundle = self._bundle(project_id)
        cache_key = (project_id, "call", f"{bundle.manifest.cache_token or bundle.manifest.indexed_at}:{focus_symbol_id}:{direction}:{depth}")
        if cache_key in self._graph_cache:
            return self._graph_cache[cache_key]
        analysis = self._analysis(project_id, bundle)
        warnings: list[str] = []
        if analysis.warnings:
            warnings.extend(analysis.warnings[:10])
        functions = {f"symbol:{item.symbol_id}": item for item in analysis.functions}
        resolved = [call for call in analysis.calls if call.callee_id and f"symbol:{call.callee_id}" in functions]
        unresolved = [call for call in analysis.calls if not call.callee_id]
        if unresolved:
            warnings.append(f"{len(unresolved)} 个调用无法保守解析，未绘制为确定边。")
        focus = focus_symbol_id
        if focus and not focus.startswith("symbol:"):
            focus = f"symbol:{focus}"
        if focus not in functions:
            focus = self._entry_function(bundle, analysis) or (next(iter(functions), None) if functions else None)
        selected: set[str] = set()
        if focus:
            selected.add(focus)
            adjacency: dict[str, list[str]] = defaultdict(list)
            for call in resolved:
                source, target = f"symbol:{call.caller_id}", f"symbol:{call.callee_id}"
                if direction in {"both", "callees"}:
                    adjacency[source].append(target)
                if direction in {"both", "callers"}:
                    adjacency[target].append(source)
            queue = deque([(focus, 0)])
            seen = {focus}
            while queue:
                current, level = queue.popleft()
                if level >= max(1, min(depth, 3)):
                    continue
                for neighbor in adjacency.get(current, []):
                    if neighbor not in seen:
                        seen.add(neighbor)
                        selected.add(neighbor)
                        queue.append((neighbor, level + 1))
        else:
            selected = set(functions)
        nodes = [self._function_node(functions[key]) for key in selected if key in functions]
        edges = [
            GraphEdge(
                id=_edge_id("calls", f"symbol:{call.caller_id}", f"symbol:{call.callee_id}", call.line, call.call_expression),
                source=f"symbol:{call.caller_id}",
                target=f"symbol:{call.callee_id}",
                relation="calls",
                file_path=call.file_path,
                line=call.line,
                evidence=call.call_expression or call.evidence,
                resolution="resolved",
                confidence="high",
            )
            for call in resolved
            if f"symbol:{call.caller_id}" in selected and f"symbol:{call.callee_id}" in selected
        ]
        if len(nodes) > 300 or len(edges) > 600:
            warnings.append("调用图较大，已限制为局部关系；可通过搜索或降低深度查看。")
        graph = GraphView(project_id=project_id, view="call", nodes=nodes[:300], edges=edges[:600], warnings=warnings, focus_id=focus, truncated=len(nodes) > 300 or len(edges) > 600)
        self._graph_cache[cache_key] = graph
        return graph

    def get_dataflow_graph(self, project_id: str, symbol_id: str, variable_name: str | None = None, direction: str = "both") -> GraphView:
        bundle = self._bundle(project_id)
        analysis = self._analysis(project_id, bundle)
        symbol_id = symbol_id.removeprefix("symbol:")
        function = next((item for item in analysis.functions if item.symbol_id == symbol_id), None)
        if function is None:
            return GraphView(project_id=project_id, view="dataflow", warnings=["未找到函数，无法生成数据流图。"], focus_id=None)
        facts = [fact for fact in analysis.facts if fact.symbol_id == symbol_id]
        if variable_name:
            facts = [fact for fact in facts if fact.variable_name == variable_name]
        node_map: dict[str, GraphNode] = {}
        edges: list[GraphEdge] = []
        function_node = self._function_node(function)
        function_node.kind = "function"
        node_map[function_node.id] = function_node
        for fact in facts:
            node_map[f"fact:{fact.fact_id}"] = self._fact_node(fact)
        for fact in facts:
            for dependency in fact.depends_on:
                dependency_id = f"fact:{dependency}"
                if dependency_id not in node_map:
                    dependency_fact = next((item for item in analysis.facts if item.fact_id == dependency), None)
                    if dependency_fact is None:
                        continue
                    node_map[dependency_id] = self._fact_node(dependency_fact)
                edges.append(
                    GraphEdge(
                        id=_edge_id("dataflow", dependency_id, f"fact:{fact.fact_id}", fact.line),
                        source=dependency_id,
                        target=f"fact:{fact.fact_id}",
                        relation="depends_on" if fact.fact_kind != "return" else "returns_local",
                        file_path=fact.file_path,
                        line=fact.line,
                        evidence=fact.expression,
                        resolution="partial" if fact.resolution != "resolved" else "resolved",
                        confidence="medium" if fact.resolution != "resolved" else "high",
                    )
                )
        calls = [call for call in analysis.calls if call.caller_id == symbol_id and call.callee_id]
        callees = {call.callee_id for call in calls}
        callee_functions = {item.symbol_id: item for item in analysis.functions if item.symbol_id in callees}
        for callee in callee_functions.values():
            node_map.setdefault(self._function_node(callee).id, self._function_node(callee))
            for param in [fact for fact in analysis.facts if fact.symbol_id == callee.symbol_id and fact.fact_kind == "parameter"]:
                node_map[f"fact:{param.fact_id}"] = self._fact_node(param)
        for call in calls:
            callee = callee_functions.get(call.callee_id or "")
            if callee is None:
                continue
            params = [fact for fact in analysis.facts if fact.symbol_id == callee.symbol_id and fact.fact_kind == "parameter"]
            for index, argument in enumerate(call.arguments):
                target = self._match_parameter(argument, params, index)
                if target is None:
                    continue
                source_fact = self._argument_fact(call, argument, facts)
                source_id = f"fact:{source_fact.fact_id}" if source_fact else f"arg:{_edge_id(call.file_path, call.line, index, argument.get('expression'))}"
                if source_id not in node_map:
                    node_map[source_id] = GraphNode(id=source_id, label=argument.get("expression", "arg")[:24], kind="variable", file_path=call.file_path, start_line=call.line, end_line=call.line, scope_symbol_id=symbol_id, language="python")
                edges.append(
                    GraphEdge(
                        id=_edge_id("passes_argument", source_id, f"fact:{target.fact_id}", call.line, index),
                        source=source_id,
                        target=f"fact:{target.fact_id}",
                        relation="passes_argument",
                        file_path=call.file_path,
                        line=call.line,
                        evidence=argument.get("expression"),
                        resolution="resolved",
                        confidence="medium",
                    )
                )
            if call.assigned_to:
                caller_fact = next((fact for fact in facts if fact.variable_name == call.assigned_to and fact.line >= call.line), None)
                return_fact = next((fact for fact in analysis.facts if fact.symbol_id == callee.symbol_id and fact.fact_kind == "return"), None)
                if caller_fact and return_fact:
                    edges.append(
                        GraphEdge(
                            id=_edge_id("returns", f"fact:{return_fact.fact_id}", f"fact:{caller_fact.fact_id}", call.line),
                            source=f"fact:{return_fact.fact_id}",
                            target=f"fact:{caller_fact.fact_id}",
                            relation="returns",
                            file_path=call.file_path,
                            line=call.line,
                            evidence=call.call_expression,
                            resolution="resolved",
                            confidence="medium",
                        )
                    )
        graph = GraphView(project_id=project_id, view="dataflow", nodes=list(node_map.values()), edges=edges, warnings=["数据流是静态代码线索，不代表运行时真实值；分支/循环来源标记为 partial。"], focus_id=function_node.id)
        return graph

    def get_node_detail(self, project_id: str, node_id: str) -> GraphNodeDetail | None:
        node = self._find_node(project_id, node_id)
        if node is None:
            return None
        detail = GraphNodeDetail(**node.model_dump())
        if node.file_path:
            try:
                text = self.manager.working_access(project_id).read_text(node.file_path)
                lines = text.splitlines()
                start = max(1, (node.start_line or 1) - 4)
                end = min(len(lines), (node.end_line or start) + 4)
                detail.source = "\n".join(f"{number:>4}  {lines[number - 1]}" for number in range(start, end + 1))
            except (OSError, ValueError):
                detail.source = ""
        call_graph = self.get_call_graph(project_id, node_id if node_id.startswith("symbol:") else None, depth=1)
        detail.incoming = [edge for edge in call_graph.edges if edge.target == node.id]
        detail.outgoing = [edge for edge in call_graph.edges if edge.source == node.id]
        labels = {item.id: item.label for item in call_graph.nodes}
        detail.callers = [{"id": edge.source, "label": labels.get(edge.source, edge.source), "line": edge.line} for edge in detail.incoming]
        detail.callees = [{"id": edge.target, "label": labels.get(edge.target, edge.target), "line": edge.line} for edge in detail.outgoing]
        detail.summary = node.docstring or node.signature or node.label
        return detail

    def get_edge_detail(self, project_id: str, edge_id: str) -> GraphEdgeDetail | None:
        for view in ("architecture", "call"):
            graph = self.get_architecture_graph(project_id) if view == "architecture" else self.get_call_graph(project_id)
            edge = next((item for item in graph.edges if item.id == edge_id), None)
            if edge:
                node_map = graph.node_map
                return GraphEdgeDetail(
                    **edge.model_dump(),
                    source_node=node_map.get(edge.source),
                    target_node=node_map.get(edge.target),
                    static_analysis_note="静态解析结果；不等于运行时调用轨迹。" if edge.relation == "calls" else "由索引中的文件/import 记录生成。",
                )
        return None

    def search_nodes(self, project_id: str, query: str, kind: str | None = None) -> list[dict[str, Any]]:
        query = (query or "").strip().lower()
        if not query:
            return []
        bundle = self._bundle(project_id)
        analysis = self._analysis(project_id, bundle)
        results: list[dict[str, Any]] = []
        for node in self.get_architecture_graph(project_id).nodes:
            if kind and node.kind != kind:
                continue
            if query in node.label.lower() or query in (node.file_path or "").lower():
                results.append({"id": node.id, "label": node.label, "kind": node.kind, "file_path": node.file_path})
        for item in analysis.functions:
            if kind and item.symbol_id and kind not in {"function", "method"}:
                continue
            if query in item.name.lower() or query in item.qualified_name.lower():
                results.append({"id": f"symbol:{item.symbol_id}", "label": item.qualified_name, "kind": "method" if item.class_name else "function", "file_path": item.file_path})
        return results[:50]

    def _find_node(self, project_id: str, node_id: str) -> GraphNode | None:
        if node_id.startswith("symbol:"):
            bundle = self._bundle(project_id)
            analysis = self._analysis(project_id, bundle)
            target = node_id.removeprefix("symbol:")
            function = next((item for item in analysis.functions if item.symbol_id == target), None)
            return self._function_node(function) if function else None
        if node_id.startswith("fact:"):
            bundle = self._bundle(project_id)
            analysis = self._analysis(project_id, bundle)
            target = node_id.removeprefix("fact:")
            fact = next((item for item in analysis.facts if item.fact_id == target), None)
            return self._fact_node(fact) if fact else None
        graph = self.get_architecture_graph(project_id)
        return graph.node_map.get(node_id)

    def _entry_function(self, bundle: IndexBundle, analysis: PythonAnalysis) -> str | None:
        for entry in bundle.entrypoints:
            for item in analysis.functions:
                if item.file_path == entry.path and (entry.line is None or abs(item.start_line - entry.line) <= 2):
                    return f"symbol:{item.symbol_id}"
        return None

    @staticmethod
    def _function_node(function: FunctionInfo) -> GraphNode:
        return GraphNode(
            id=f"symbol:{function.symbol_id}",
            label=function.name,
            kind="method" if function.class_name else "function",
            file_path=function.file_path,
            start_line=function.start_line,
            end_line=function.end_line,
            language="python",
            qualified_name=function.qualified_name,
            signature=function.signature,
            scope_symbol_id=function.symbol_id,
            metadata={"parameters": function.parameters, "class_name": function.class_name},
        )

    @staticmethod
    def _fact_node(fact: DataFlowFact) -> GraphNode:
        return GraphNode(
            id=f"fact:{fact.fact_id}",
            label=fact.variable_name,
            kind="parameter" if fact.fact_kind == "parameter" else "return" if fact.fact_kind == "return" else "variable",
            file_path=fact.file_path,
            start_line=fact.line,
            end_line=fact.line,
            language="python",
            scope_symbol_id=fact.symbol_id,
            metadata={"fact_kind": fact.fact_kind, "expression": fact.expression, "resolution": fact.resolution},
        )

    @staticmethod
    def _match_parameter(argument: dict[str, Any], params: list[DataFlowFact], index: int) -> DataFlowFact | None:
        if not params:
            return None
        if argument.get("kind") == "keyword" and argument.get("name"):
            return next((param for param in params if param.variable_name == argument["name"]), None)
        return params[index] if index < len(params) else None

    @staticmethod
    def _argument_fact(call: CallSiteRecord, argument: dict[str, Any], facts: list[DataFlowFact]) -> DataFlowFact | None:
        expression = (argument.get("expression") or "").strip()
        if not re.fullmatch(r"[A-Za-z_]\w*", expression):
            return None
        candidates = [fact for fact in facts if fact.variable_name == expression and fact.line <= call.line]
        return max(candidates, key=lambda item: item.line) if candidates else None
