"""Python AST 调用点分析：函数/方法、调用、参数与返回值接收。

只做静态、保守的解析：
- 同文件函数、当前类 self/cls 方法、显式 from/import 映射可以解析；
- 对象类型未知的 obj.foo()、getattr、动态分派保留为 unresolved；
- 不按同名函数跨文件盲目连边。
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterable

from repo_pilot.schemas.dataflow import CallSiteRecord, FunctionInfo, PythonAnalysis
from repo_pilot.schemas.project import ImportRecord, SymbolRecord
from repo_pilot.utils.hashing import symbol_id


class PythonCallAnalyzer:
    def __init__(self, *, max_calls: int = 3000):
        self.max_calls = max_calls

    def analyze(
        self,
        files: dict[str, str],
        symbols: list[SymbolRecord],
        imports: list[ImportRecord],
    ) -> PythonAnalysis:
        analysis = PythonAnalysis()
        symbols_by_file: dict[str, list[SymbolRecord]] = {}
        for symbol in symbols:
            symbols_by_file.setdefault(symbol.file_path, []).append(symbol)

        trees: dict[str, ast.Module] = {}
        for path, source in files.items():
            try:
                trees[path] = ast.parse(source, filename=path)
            except (SyntaxError, ValueError) as exc:
                analysis.warnings.append(f"{path}: Python 解析失败：{exc}")

        functions: list[FunctionInfo] = []
        for path, tree in trees.items():
            functions.extend(self._collect_functions(path, tree, symbols_by_file.get(path, [])))
        analysis.functions = functions
        by_id = {item.symbol_id: item for item in functions}
        same_file: dict[str, list[FunctionInfo]] = {}
        by_class: dict[tuple[str, str], list[FunctionInfo]] = {}
        for item in functions:
            same_file.setdefault(item.file_path, []).append(item)
            if item.class_name:
                by_class.setdefault((item.file_path, item.class_name), []).append(item)

        imports_by_file: dict[str, list[ImportRecord]] = {}
        for record in imports:
            imports_by_file.setdefault(record.source_file, []).append(record)
        symbol_ids = {(item.file_path, item.qualified_name, item.start_line): item.symbol_id for item in functions}

        for path, tree in trees.items():
            import_map, module_map = self._import_maps(path, imports_by_file.get(path, []), same_file)
            for node in tree.body:
                self._walk_scope(
                    node,
                    path=path,
                    current=None,
                    class_name=None,
                    class_stack=[],
                    function_stack=[],
                    same_file={item.name: item for item in same_file.get(path, []) if not item.class_name},
                    by_class=by_class,
                    import_map=import_map,
                    module_map=module_map,
                    analysis=analysis,
                )
        # Keep only functions that are real symbols or are referenced by a call.
        known = {item.symbol_id for item in functions}
        analysis.calls = [call for call in analysis.calls if call.caller_id in known][: self.max_calls]
        for call in analysis.calls:
            lines = files.get(call.file_path, "").splitlines()
            if 0 < call.line <= len(lines):
                import re

                match = re.match(r"\s*([A-Za-z_]\w*)\s*=", lines[call.line - 1])
                if match:
                    call.assigned_to = match.group(1)
        return analysis

    def _collect_functions(self, path: str, tree: ast.Module, symbols: list[SymbolRecord]) -> list[FunctionInfo]:
        result: list[FunctionInfo] = []
        symbol_at = {(item.start_line, item.qualified_name): item for item in symbols if item.kind in {"function", "method"}}
        symbol_by_line = {item.start_line: item for item in symbols if item.kind in {"function", "method"}}

        def visit(node: ast.AST, class_stack: list[str], function_stack: list[str]) -> None:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualified = ".".join([*class_stack, *function_stack[-1:], node.name]) if function_stack else ".".join([*class_stack, node.name])
                class_name = class_stack[-1] if class_stack else None
                symbol = symbol_at.get((node.lineno, qualified)) or symbol_by_line.get(node.lineno)
                sid = symbol.symbol_id if symbol else symbol_id("python", path, qualified, node.lineno)
                params = [arg.arg for arg in [*getattr(node.args, "posonlyargs", []), *node.args.args]]
                keyword_only = [arg.arg for arg in node.args.kwonlyargs]
                result.append(
                    FunctionInfo(
                        symbol_id=sid,
                        name=node.name,
                        qualified_name=qualified,
                        class_name=symbol.parent_symbol.split(".")[-1] if symbol and symbol.parent_symbol else class_name,
                        file_path=path,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
                        parameters=[*params, *keyword_only],
                        positional_parameters=params,
                        keyword_only_parameters=keyword_only,
                        signature=f"{node.name}({', '.join([*params, *keyword_only])})",
                    )
                )
                for child in node.body:
                    visit(child, class_stack, [*function_stack, node.name])
                return
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    visit(child, [*class_stack, node.name], function_stack)
                return
            for child in ast.iter_child_nodes(node):
                visit(child, class_stack, function_stack)

        visit(tree, [], [])
        return result

    def _import_maps(
        self,
        path: str,
        records: Iterable[ImportRecord],
        same_file: dict[str, list[FunctionInfo]],
    ) -> tuple[dict[str, tuple[str, str]], dict[str, str]]:
        """Return local-name -> (target file, target symbol), and module alias -> target file."""
        import_map: dict[str, tuple[str, str]] = {}
        module_map: dict[str, str] = {}
        for record in records:
            target = record.resolved_path
            if not target:
                continue
            raw = (record.raw or "").strip()
            if record.kind == "import" and not raw.startswith("from "):
                # import pkg.mod [as alias]
                alias = record.names[0] if record.names else record.module.split(".")[-1]
                module_map[alias] = target
                continue
            # from pkg import name [as alias], ...
            names_part = raw.split(" import ", 1)[-1] if " import " in raw else ""
            for piece in names_part.strip("() ").split(","):
                piece = piece.strip()
                if not piece or piece == "*":
                    continue
                bits = piece.split(" as ", 1)
                original = bits[0].strip()
                local = bits[1].strip() if len(bits) == 2 else original
                import_map[local] = (target, original)
        return import_map, module_map

    def _walk_scope(
        self,
        node: ast.AST,
        *,
        path: str,
        current: FunctionInfo | None,
        class_name: str | None,
        class_stack: list[str],
        function_stack: list[str],
        same_file: dict[str, FunctionInfo],
        by_class: dict[tuple[str, str], list[FunctionInfo]],
        import_map: dict[str, tuple[str, str]],
        module_map: dict[str, str],
        analysis: PythonAnalysis,
    ) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualified = ".".join([*class_stack, *function_stack[-1:], node.name]) if function_stack else ".".join([*class_stack, node.name])
            fn = next((item for item in analysis.functions if item.file_path == path and item.qualified_name == qualified and item.start_line == node.lineno), None)
            if fn is None:
                return
            for child in node.body:
                self._walk_scope(
                    child,
                    path=path,
                    current=fn,
                    class_name=class_name,
                    class_stack=class_stack,
                    function_stack=[*function_stack, node.name],
                    same_file=same_file,
                    by_class=by_class,
                    import_map=import_map,
                    module_map=module_map,
                    analysis=analysis,
                )
            return
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                self._walk_scope(
                    child,
                    path=path,
                    current=current,
                    class_name=node.name,
                    class_stack=[*class_stack, node.name],
                    function_stack=function_stack,
                    same_file=same_file,
                    by_class=by_class,
                    import_map=import_map,
                    module_map=module_map,
                    analysis=analysis,
                )
            return
        if current is not None and isinstance(node, ast.Call):
            self._record_call(
                node,
                path=path,
                current=current,
                class_name=class_name,
                same_file=same_file,
                by_class=by_class,
                import_map=import_map,
                module_map=module_map,
                analysis=analysis,
            )
        for child in ast.iter_child_nodes(node):
            self._walk_scope(
                child,
                path=path,
                current=current,
                class_name=class_name,
                class_stack=class_stack,
                function_stack=function_stack,
                same_file=same_file,
                by_class=by_class,
                import_map=import_map,
                module_map=module_map,
                analysis=analysis,
            )

    def _record_call(
        self,
        node: ast.Call,
        *,
        path: str,
        current: FunctionInfo,
        class_name: str | None,
        same_file: dict[str, FunctionInfo],
        by_class: dict[tuple[str, str], list[FunctionInfo]],
        import_map: dict[str, tuple[str, str]],
        module_map: dict[str, str],
        analysis: PythonAnalysis,
    ) -> None:
        name, base = self._callee_parts(node.func)
        if not name:
            return
        candidates: list[FunctionInfo] = []
        if base in {"self", "cls"} and class_name:
            candidates = list(by_class.get((path, class_name), []))
        elif base and base in module_map:
            candidates = [item for item in analysis.functions if item.file_path == module_map[base] and item.name == name]
        elif base is None:
            target = same_file.get(name)
            if target:
                candidates = [target]
            elif name in import_map:
                target_file, original = import_map[name]
                candidates = [item for item in analysis.functions if item.file_path == target_file and item.name == original]
        else:
            # from module import module_name; module_name.func()
            imported = import_map.get(base)
            if imported:
                target_file, _ = imported
                candidates = [item for item in analysis.functions if item.file_path == target_file and item.name == name]

        resolution = "unresolved"
        callee = None
        if len(candidates) == 1:
            callee = candidates[0]
            resolution = "resolved"
        elif len(candidates) > 1:
            resolution = "ambiguous"
        args: list[dict] = []
        for arg in node.args:
            args.append({"kind": "positional", "expression": ast.unparse(arg), "line": getattr(arg, "lineno", node.lineno)})
        for keyword in node.keywords:
            args.append({"kind": "keyword", "name": keyword.arg or "", "expression": ast.unparse(keyword.value), "line": getattr(keyword.value, "lineno", node.lineno)})
        assigned_to = self._assigned_target(node)
        analysis.calls.append(
            CallSiteRecord(
                caller_id=current.symbol_id,
                callee_name=name,
                callee_id=callee.symbol_id if callee else None,
                file_path=path,
                line=node.lineno,
                call_expression=ast.unparse(node)[:500],
                arguments=args,
                assigned_to=assigned_to,
                resolution=resolution,
                candidates=[item.symbol_id for item in candidates],
                evidence=f"{ast.unparse(node.func)} → {callee.qualified_name if callee else 'unresolved'}",
            )
        )

    @staticmethod
    def _callee_parts(node: ast.AST) -> tuple[str | None, str | None]:
        if isinstance(node, ast.Name):
            return node.id, None
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name):
                return node.attr, node.value.id
            return node.attr, None
        return None, None

    @staticmethod
    def _assigned_target(node: ast.Call) -> str | None:
        # The parent Assign is not available here; GraphService fills it from source if needed.
        return None
