"""GraphService：项目架构图、Python 调用图、数据流图与节点/边详情。"""

from __future__ import annotations

import ast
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
from repo_pilot.schemas.graph import ExecutionFlow, GraphEdge, GraphEdgeDetail, GraphNode, GraphNodeDetail, GraphView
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
        symbols = {item.symbol_id: item for item in bundle.symbols}
        return [
            {
                "id": f"symbol:{item.symbol_id}",
                "label": item.qualified_name,
                "name": item.name,
                "class_name": item.class_name,
                "file_path": item.file_path,
                "start_line": item.start_line,
                "end_line": item.end_line,
                "signature": item.signature,
                "parameters": item.parameters,
                "return_type": item.return_type,
                "kind": "method" if item.class_name else "function",
                "docstring": getattr(symbols.get(item.symbol_id), "docstring", None),
            }
            for item in analysis.functions
        ]

    def get_python_analysis(self, project_id: str) -> PythonAnalysis:
        bundle = self._bundle(project_id)
        return self._analysis(project_id, bundle)

    def get_entrypoints(self, project_id: str) -> list[dict[str, Any]]:
        return [
            {
                "id": flow.entry_symbol_id or "",
                "label": flow.label,
                "file_path": flow.entry_path,
                "line": flow.entry_line,
                "entry_name": flow.entry_kind,
                "rule": flow.entry_kind,
                "confidence": flow.confidence,
            }
            for flow in self.get_execution_flows(project_id)
            if flow.resolution == "resolved" and flow.entry_symbol_id
        ]

    def get_execution_flows(self, project_id: str) -> list[ExecutionFlow]:
        bundle = self._bundle(project_id)
        analysis = self._analysis(project_id, bundle)
        working = self.manager.working_access(project_id)
        functions = analysis.functions
        by_file: dict[str, list[FunctionInfo]] = {}
        for item in functions:
            by_file.setdefault(item.file_path, []).append(item)
        flows: list[ExecutionFlow] = []
        for entry in bundle.entrypoints:
            flow = self._flow_for_entry(project_id, entry, analysis, by_file, working)
            if flow is not None:
                flows.append(flow)
        # Never fall back to arbitrary functions. Unresolved entries remain visible with warnings.
        return flows

    def _flow_for_entry(self, project_id: str, entry: Any, analysis: PythonAnalysis, by_file: dict[str, list[FunctionInfo]], working: Any) -> ExecutionFlow | None:
        kind = entry.kind
        if kind == "python_console_script":
            target = (entry.description or "").strip()
            match = re.match(r"([A-Za-z_][\w.]*):([A-Za-z_]\w*)", target)
            if not match:
                return ExecutionFlow(flow_id=self._flow_id("console", entry.path, entry.name), label=f"console script · {entry.name}", entry_kind=kind, entry_path=entry.path, entry_line=entry.line, resolution="unresolved", confidence=entry.confidence, description=target, evidence=entry.rule, warnings=["console script 目标无法解析为 module:function"])
            module, function_name = match.groups()
            candidates = [item for item in analysis.functions if item.name == function_name and (item.file_path == module.replace(".", "/") + ".py" or item.file_path.endswith("/" + module.replace(".", "/") + ".py") or item.file_path == module.replace(".", "/") + "/__init__.py")]
            return self._resolved_flow("console", entry, candidates, entry_expression=f"{module}:{function_name}", evidence=entry.rule)

        if kind in {"python_main", "python_package_main"}:
            targets = self._main_guard_targets(working, entry.path)
            if not targets:
                return ExecutionFlow(flow_id=self._flow_id("main", entry.path, entry.name, str(entry.line or "")), label=f"{entry.name} · {entry.path}", entry_kind=kind, entry_path=entry.path, entry_line=entry.line, resolution="unresolved", confidence=entry.confidence, description=entry.description, evidence=entry.rule, warnings=["未找到 main guard 中可映射的项目内部函数；可用“指定函数局部关系”手动探索"])
            candidates: list[FunctionInfo] = []
            for target in targets:
                candidates.extend([item for item in by_file.get(entry.path, []) if item.name == target["function_name"]])
            unique = {item.symbol_id: item for item in candidates}
            return self._resolved_flow("main_guard", entry, list(unique.values()), entry_expression=targets[0]["expression"], evidence=targets[0]["evidence"])

        if kind in {"java_main", "cpp_main"}:
            candidates = [item for item in analysis.functions if item.name == "main"]
            return self._resolved_flow("symbol", entry, candidates, entry_expression=entry.name, evidence=entry.rule)
        return None

    def _resolved_flow(self, source_kind: str, entry: Any, candidates: list[FunctionInfo], *, entry_expression: str = "", evidence: str = "") -> ExecutionFlow:
        unique = {item.symbol_id: item for item in candidates}
        warnings: list[str] = []
        resolution = "resolved"
        chosen = None
        if len(unique) == 1:
            chosen = next(iter(unique.values()))
        elif len(unique) > 1:
            resolution = "ambiguous"
            warnings.append("入口候选不唯一，未自动选择；请使用“指定函数局部关系”。")
        else:
            resolution = "unresolved"
            warnings.append("入口无法映射到项目内部函数，未回退到其他函数。")
        line = chosen.start_line if chosen else entry.line
        expression = entry_expression or (chosen.name + "()" if chosen else "")
        return ExecutionFlow(
            flow_id=self._flow_id(source_kind, entry.path, chosen.qualified_name if chosen else entry.name, str(line or "")),
            label=f"{chosen.qualified_name}() · {entry.path}:{line}" if chosen else f"{entry.name} · {entry.path}",
            entry_kind=source_kind,
            entry_path=entry.path,
            entry_line=line,
            entry_symbol_id=f"symbol:{chosen.symbol_id}" if chosen else None,
            entry_expression=expression,
            confidence=entry.confidence,
            resolution=resolution,
            description=entry.description,
            evidence=evidence or entry.rule,
            warnings=warnings,
        )

    @staticmethod
    def _flow_id(kind: str, *parts: Any) -> str:
        import hashlib

        return "flow:" + hashlib.sha1(("|".join([kind, *[str(part) for part in parts]])).encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _main_guard_targets(working: Any, rel_path: str) -> list[dict[str, Any]]:
        try:
            source = working.read_text(rel_path)
            tree = ast.parse(source)
        except Exception:
            return []
        targets: list[dict[str, Any]] = []
        for node in tree.body:
            if not isinstance(node, ast.If):
                continue
            text = ast.unparse(node.test).replace(" ", "")
            if not (("__name__==\"__main__\"" in text) or ("__name__=='__main__'" in text) or ("\"__main__\"==__name__" in text)):
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                    targets.append({"function_name": child.func.id, "expression": ast.unparse(child), "line": child.lineno, "evidence": ast.unparse(node)[:600]})
        return targets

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
        files = [record for record in bundle.files if not record.is_binary]
        project_node = GraphNode(id=f"project:{project_id}", label=name, kind="project", language=None, metadata={"file_count": len(files), "top_level_dirs": sorted({item.path.split("/")[0] for item in files if "/" in item.path})})
        nodes: list[GraphNode] = [project_node]
        edges: list[GraphEdge] = []
        warnings: list[str] = []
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
                descendants = [item for item in files if item.path.startswith(path + "/")]
                node = GraphNode(id=f"dir:{path}", label=label, kind="directory", file_path=path, parent_id=f"dir:{'/'.join(parts[:index - 1])}" if index > 1 else project_node.id, metadata={"file_count": len(descendants), "child_count": len({item.path[len(path) + 1:].split("/")[0] for item in descendants if "/" in item.path[len(path) + 1:]})})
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
                    metadata={"size_bytes": record.size_bytes, "language": record.language, "lines": record.lines},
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

    def get_index_token(self, project_id: str) -> str:
        bundle = self._bundle(project_id)
        return bundle.manifest.cache_token or bundle.manifest.indexed_at

    def get_function_architecture_graph(
        self, project_id: str, file_path: str | None = None
    ) -> GraphView:
        """函数级架构图：代码文件为根，类和函数为节点，函数/方法为叶子。"""
        bundle = self._bundle(project_id)
        files = {record.path: record for record in bundle.files}
        if not file_path:
            file_path = next(
                (
                    record.path
                    for record in bundle.files
                    if not record.is_binary and record.path.endswith(".py")
                ),
                None,
            )
        if not file_path or file_path not in files:
            return GraphView(
                project_id=project_id,
                view="architecture",
                warnings=["请选择一个可展示的代码文件。"],
                focus_id=None,
            )
        record = files[file_path]
        token = bundle.manifest.cache_token or bundle.manifest.indexed_at
        cache_key = (project_id, "architecture-functions", f"{token}:{file_path}")
        if cache_key in self._graph_cache:
            return self._graph_cache[cache_key]

        file_node = GraphNode(
            id=f"file:{file_path}",
            label=file_path.rsplit("/", 1)[-1],
            kind="file",
            file_path=file_path,
            language=record.language,
            start_line=1,
            end_line=max(1, record.lines),
            metadata={
                "size_bytes": record.size_bytes,
                "language": record.language,
                "lines": record.lines,
            },
        )
        nodes: list[GraphNode] = [file_node]
        edges: list[GraphEdge] = []
        if file_path.endswith(".py") and not record.is_binary:
            class_symbols = [
                item
                for item in bundle.symbols
                if item.file_path == file_path and item.kind == "class"
            ]
            class_by_name: dict[str, str] = {}
            for symbol in sorted(
                class_symbols, key=lambda item: (item.start_line, item.qualified_name)
            ):
                parent_id = file_node.id
                node_id = f"symbol:{symbol.symbol_id}"
                nodes.append(
                    GraphNode(
                        id=node_id,
                        label=symbol.qualified_name or symbol.name,
                        kind="class",
                        file_path=file_path,
                        start_line=symbol.start_line,
                        end_line=symbol.end_line,
                        parent_id=parent_id,
                        language="python",
                        qualified_name=symbol.qualified_name or symbol.name,
                        signature=symbol.signature,
                        docstring=symbol.docstring,
                        metadata={"class_name": symbol.name},
                    )
                )
                edges.append(
                    GraphEdge(
                        id=_edge_id("contains", parent_id, node_id),
                        source=parent_id,
                        target=node_id,
                        relation="contains",
                        file_path=file_path,
                        resolution="resolved",
                        confidence="high",
                    )
                )
                class_by_name[symbol.name] = node_id
            analysis = self._analysis(project_id, bundle)
            for function in analysis.functions:
                if function.file_path != file_path:
                    continue
                parent_id = file_node.id
                if function.class_name and function.class_name in class_by_name:
                    parent_id = class_by_name[function.class_name]
                node_id = f"symbol:{function.symbol_id}"
                symbol = next(
                    (item for item in bundle.symbols if item.symbol_id == function.symbol_id),
                    None,
                )
                nodes.append(
                    GraphNode(
                        id=node_id,
                        label=function.qualified_name or function.name,
                        kind="method" if function.class_name else "function",
                        file_path=file_path,
                        start_line=function.start_line,
                        end_line=function.end_line,
                        parent_id=parent_id,
                        language="python",
                        qualified_name=function.qualified_name,
                        signature=function.signature,
                        docstring=getattr(symbol, "docstring", None),
                        scope_symbol_id=function.symbol_id,
                        metadata={
                            "parameters": function.parameters,
                            "class_name": function.class_name,
                        },
                    )
                )
                edges.append(
                    GraphEdge(
                        id=_edge_id("contains", parent_id, node_id),
                        source=parent_id,
                        target=node_id,
                        relation="contains",
                        file_path=file_path,
                        resolution="resolved",
                        confidence="high",
                    )
                )
        warnings = [] if file_path.endswith(".py") else ["该文件不是 Python 文件，函数级视图只显示文件节点。"]
        graph = GraphView(
            project_id=project_id,
            view="architecture",
            nodes=nodes,
            edges=edges,
            warnings=warnings,
            focus_id=file_node.id,
        )
        self._graph_cache[cache_key] = graph
        return graph

    def get_call_graph_for_flow(self, project_id: str, flow_id: str, depth: int | None = 2) -> GraphView:
        flow = next((item for item in self.get_execution_flows(project_id) if item.flow_id == flow_id), None)
        if flow is None:
            return GraphView(project_id=project_id, view="call", warnings=["未找到执行流程；不会回退到其他入口或函数。"])
        if flow.resolution != "resolved" or not flow.entry_symbol_id:
            return GraphView(project_id=project_id, view="call", warnings=[*(flow.warnings or []), "该入口未映射到可靠函数，不能生成执行流程。"], focus_id=None)
        return self.get_call_graph(project_id, flow.entry_symbol_id, "callees", depth=depth)

    def get_function_neighborhood(self, project_id: str, symbol_id: str, direction: str = "both", depth: int = 1) -> GraphView:
        return self.get_call_graph(project_id, symbol_id, direction, depth=depth)

    def get_call_graph(self, project_id: str, focus_symbol_id: str | None = None, direction: str = "callees", depth: int | None = 2) -> GraphView:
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
        roots: list[str] = []
        if focus in functions:
            roots = [focus]
        elif focus_symbol_id is None:
            roots = [flow.entry_symbol_id for flow in self.get_execution_flows(project_id) if flow.resolution == "resolved" and flow.entry_symbol_id in functions]
            if not roots:
                warnings.append("未识别到可靠执行入口；请使用“指定函数局部关系”手动选择函数。")
        else:
            warnings.append("指定函数不存在，未回退到其他函数。")
        adjacency: dict[str, list[str]] = defaultdict(list)
        for call in resolved:
            source, target = f"symbol:{call.caller_id}", f"symbol:{call.callee_id}"
            if direction in {"both", "callees"}:
                adjacency[source].append(target)
            if direction in {"both", "callers"}:
                adjacency[target].append(source)
        selected: set[str] = set()
        queue = deque((root, 0) for root in roots if root in functions)
        seen = {root for root in roots if root in functions}
        selected.update(seen)
        order = list(roots)
        while queue:
            current, level = queue.popleft()
            if depth is not None and level >= max(1, min(depth, 8)):
                continue
            for neighbor in adjacency.get(current, []):
                if neighbor not in seen:
                    seen.add(neighbor)
                    selected.add(neighbor)
                    order.append(neighbor)
                    queue.append((neighbor, level + 1))
        ordered_ids = [item for item in dict.fromkeys(order) if item in selected]
        nodes = [self._function_node(functions[key]) for key in ordered_ids if key in functions]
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
        truncated = False
        if len(nodes) > 300:
            nodes = nodes[:300]
            kept = {node.id for node in nodes}
            edges = [edge for edge in edges if edge.source in kept and edge.target in kept]
            truncated = True
        if len(edges) > 600:
            edges = edges[:600]
            truncated = True
        if truncated:
            warnings.append("调用图较大，已限制显示；保留了一个完整的节点-边子图。")
        graph = GraphView(project_id=project_id, view="call", nodes=nodes, edges=edges, warnings=warnings, focus_id=ordered_ids[0] if ordered_ids else None, truncated=truncated)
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
        if node_id.startswith("symbol:") or node_id.startswith("fact:"):
            detail.incoming = [edge for edge in call_graph.edges if edge.target == node.id]
            detail.outgoing = [edge for edge in call_graph.edges if edge.source == node.id]
        else:
            architecture = self.get_architecture_graph(project_id, depth=2)
            detail.incoming = [edge for edge in architecture.edges if edge.target == node.id]
            detail.outgoing = [edge for edge in architecture.edges if edge.source == node.id]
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
        seen_ids = {item["id"] for item in results}
        for symbol in bundle.symbols:
            if symbol.kind != "class":
                continue
            if kind and kind != "class":
                continue
            if symbol.file_path and (query in symbol.name.lower() or query in (symbol.qualified_name or "").lower()):
                result_id = f"symbol:{symbol.symbol_id}"
                if result_id in seen_ids:
                    continue
                results.append(
                    {
                        "id": result_id,
                        "label": symbol.qualified_name or symbol.name,
                        "kind": "class",
                        "file_path": symbol.file_path,
                    }
                )
                seen_ids.add(result_id)
        return results[:50]

    def _find_node(self, project_id: str, node_id: str) -> GraphNode | None:
        if node_id.startswith("symbol:"):
            bundle = self._bundle(project_id)
            analysis = self._analysis(project_id, bundle)
            target = node_id.removeprefix("symbol:")
            function = next((item for item in analysis.functions if item.symbol_id == target), None)
            if function:
                node = self._function_node(function)
                symbol = next(
                    (item for item in bundle.symbols if item.symbol_id == target), None
                )
                if symbol is not None and symbol.docstring:
                    node = node.model_copy(update={"docstring": symbol.docstring})
                return node
            symbol = next(
                (
                    item
                    for item in bundle.symbols
                    if item.symbol_id == target and item.kind == "class"
                ),
                None,
            )
            if symbol is not None:
                return GraphNode(
                    id=node_id,
                    label=symbol.qualified_name or symbol.name,
                    kind="class",
                    file_path=symbol.file_path,
                    start_line=symbol.start_line,
                    end_line=symbol.end_line,
                    language=symbol.language,
                    qualified_name=symbol.qualified_name,
                    signature=symbol.signature,
                    docstring=symbol.docstring,
                    metadata={"class_name": symbol.name},
                )
            return None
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
            label=function.qualified_name or function.name,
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
