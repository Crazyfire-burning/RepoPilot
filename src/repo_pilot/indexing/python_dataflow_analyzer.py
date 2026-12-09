"""Python 基础数据流分析：参数、赋值、读取、返回与简单依赖。

第一版只处理函数内直线语句和保守的分支/循环候选；不承诺 SSA、PDG
或运行时值。所有事实都保留文件与行号，无法唯一确定时标记 partial/ambiguous。
"""

from __future__ import annotations

import ast
from collections import defaultdict
from typing import Iterable

from repo_pilot.schemas.dataflow import DataFlowFact, FunctionInfo


class PythonDataflowAnalyzer:
    def analyze(self, files: dict[str, str], functions: Iterable[FunctionInfo]) -> list[DataFlowFact]:
        facts: list[DataFlowFact] = []
        for info in functions:
            source = files.get(info.file_path)
            if not source:
                continue
            try:
                tree = ast.parse(source, filename=info.file_path)
            except (SyntaxError, ValueError):
                continue
            node = self._find_function(tree, info)
            if node is None:
                continue
            facts.extend(self._analyze_function(info, node))
        return facts

    @staticmethod
    def _find_function(tree: ast.Module, info: FunctionInfo) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == info.name and node.lineno == info.start_line:
                return node
        return None

    def _analyze_function(self, info: FunctionInfo, node: ast.AST) -> list[DataFlowFact]:
        facts: list[DataFlowFact] = []
        definitions: dict[str, list[str]] = defaultdict(list)
        local_names: set[str] = set(info.parameters)
        branch_depth = 0

        def add(kind: str, name: str, line: int, expression: str | None = None, depends_on: list[str] | None = None, note: str = "") -> str:
            depends_on = list(dict.fromkeys(depends_on or []))
            fact_id = f"df:{info.symbol_id}:{kind}:{line}:{name}"
            if any(item.fact_id == fact_id for item in facts):
                fact_id += f":{len(facts)}"
            facts.append(
                DataFlowFact(
                    fact_id=fact_id,
                    symbol_id=info.symbol_id,
                    variable_name=name,
                    fact_kind=kind,
                    file_path=info.file_path,
                    line=line,
                    expression=(expression or "")[:500] or None,
                    depends_on=depends_on,
                    resolution="partial" if branch_depth else "resolved",
                    resolution_note=note or ("控制流分支/循环内的候选，未做路径敏感合并" if branch_depth else ""),
                )
            )
            return fact_id

        for param in info.parameters:
            definitions[param].append(add("parameter", param, info.start_line, param))

        def latest(name: str) -> list[str]:
            return definitions.get(name, [])

        def names_in(node: ast.AST) -> list[str]:
            return [item.id for item in ast.walk(node) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load) and item.id in local_names]

        def handle_target(node: ast.AST, line: int, expression: str | None, deps: list[str]) -> None:
            if isinstance(node, ast.Name):
                local_names.add(node.id)
                fid = add("definition", node.id, line, expression, deps)
                definitions[node.id].append(fid)
            elif isinstance(node, (ast.Tuple, ast.List)):
                for item in node.elts:
                    handle_target(item, line, expression, deps)

        def scan(node: ast.AST) -> None:
            nonlocal branch_depth
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                return
            if isinstance(node, (ast.For, ast.AsyncFor)):
                branch_depth += 1
                deps = [fid for name in names_in(node.iter) for fid in latest(name)]
                handle_target(node.target, getattr(node, "lineno", 1), ast.unparse(node.iter), deps)
                for child in [*node.body, *node.orelse]:
                    scan(child)
                branch_depth -= 1
                return
            if isinstance(node, (ast.If, ast.While, ast.Try, ast.Match)):
                branch_depth += 1
                for child in ast.iter_child_nodes(node):
                    scan(child)
                branch_depth -= 1
                return
            if isinstance(node, ast.Assign):
                deps = [fid for name in names_in(node.value) for fid in latest(name)]
                for target in node.targets:
                    handle_target(target, getattr(node, "lineno", 1), ast.unparse(node.value), deps)
                scan(node.value)
                return
            if isinstance(node, ast.AnnAssign) and node.value is not None:
                deps = [fid for name in names_in(node.value) for fid in latest(name)]
                handle_target(node.target, getattr(node, "lineno", 1), ast.unparse(node.value), deps)
                scan(node.value)
                return
            if isinstance(node, (ast.For, ast.AsyncFor)):
                # handled by branch branch above, but kept for completeness
                return
            if isinstance(node, ast.Return):
                names = names_in(node.value) if node.value is not None else []
                deps = [fid for name in names for fid in latest(name)]
                add("return", "return", getattr(node, "lineno", 1), ast.unparse(node.value) if node.value is not None else "return", deps)
                return
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in local_names:
                deps = latest(node.id)
                add("use", node.id, getattr(node, "lineno", 1), node.id, deps)
                return
            for child in ast.iter_child_nodes(node):
                scan(child)

        # Collect local names first so use detection does not treat every identifier as a variable.
        for item in ast.walk(node):
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    for target_name in ast.walk(target):
                        if isinstance(target_name, ast.Name):
                            local_names.add(target_name.id)
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                local_names.add(item.target.id)
            elif isinstance(item, (ast.For, ast.AsyncFor)) and isinstance(item.target, ast.Name):
                local_names.add(item.target.id)
            elif isinstance(item, ast.arg):
                local_names.add(item.arg)

        for statement in getattr(node, "body", []):
            scan(statement)
        return facts
