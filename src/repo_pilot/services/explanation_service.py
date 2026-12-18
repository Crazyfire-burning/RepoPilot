"""Pre-generated node / flow explanations for the original graph stack.

The default explanation is deterministic: it is assembled from the index,
real source lines, AST facts, imports, entries and call sites.  The LLM path is
kept only as an optional refinement and always keeps the structured facts in
the prompt so a summary cannot drift away from the code.
"""

from __future__ import annotations

import ast
import json
import re
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from repo_pilot.agents.llm import LLMClient, build_llm
from repo_pilot.config import Settings, get_settings
from repo_pilot.indexing.index_builder import IndexBundle, load_index
from repo_pilot.language.registry import display_name
from repo_pilot.services.graph_service import GraphService
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_json, write_json_atomic

_CACHE_VERSION = 5


def _short(text: Any, limit: int = 120) -> str:
    value = " ".join(str(text or "").split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _doc(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    return _short(text, 320)


def _render_sections(sections: list[tuple[str, list[str]]]) -> str:
    """Render fixed explanation sections as bold headings plus bullet lists."""
    blocks: list[str] = []
    for title, items in sections:
        body = "\n".join(
            f"- {str(item).strip()}" for item in items if str(item).strip()
        ) or "- 无"
        blocks.append(f"**{title}**\n\n{body}")
    return "\n\n".join(blocks)


def _limit_items(items: list[str], limit: int, unit: str = "项") -> list[str]:
    if len(items) <= limit:
        return items
    return [*items[:limit], f"其余 {len(items) - limit} {unit}未列出。"]


_FILE_ROLE_HINTS = {
    ".gitignore": "Git 忽略规则文件。",
    ".gitattributes": "Git 属性配置文件。",
    ".dockerignore": "容器构建忽略规则文件。",
    ".editorconfig": "编辑器格式约定文件。",
    ".env": "环境变量配置文件。",
    ".env.example": "环境变量配置样例文件。",
    ".flake8": "flake8 检查配置文件。",
    ".prettierrc": "代码格式化配置文件。",
    "__init__.py": "Python 包初始化文件。",
    "build.gradle": "Java Gradle 构建配置文件。",
    "cargo.toml": "Rust 项目配置文件。",
    "cmakelists.txt": "CMake 构建配置文件。",
    "conftest.py": "pytest 共享配置与夹具。",
    "dockerfile": "容器构建配置文件。",
    "go.mod": "Go 模块配置文件。",
    "go.sum": "Go 依赖校验文件。",
    "gradle.properties": "Gradle 构建属性文件。",
    "license": "许可证文本。",
    "license.md": "许可证文本。",
    "license.txt": "许可证文本。",
    "makefile": "构建任务配置文件。",
    "mypy.ini": "mypy 类型检查配置文件。",
    "package-lock.json": "Node.js 依赖锁定文件。",
    "package.json": "Node.js 项目配置与依赖文件。",
    "pnpm-lock.yaml": "pnpm 依赖锁定文件。",
    "pom.xml": "Java Maven 项目配置文件。",
    "pyproject.toml": "Python 项目与依赖配置文件。",
    "pytest.ini": "pytest 配置文件。",
    "readme": "项目说明文档。",
    "readme.md": "项目说明文档。",
    "readme.rst": "项目说明文档。",
    "setup.cfg": "Python 打包配置文件。",
    "setup.py": "Python 打包脚本。",
    "tsconfig.json": "TypeScript 编译配置文件。",
}

_FILE_SUFFIX_HINTS = {
    ".md": "Markdown 文档。",
    ".rst": "reStructuredText 文档。",
    ".py": "Python 源文件。",
    ".java": "Java 源文件。",
    ".js": "JavaScript 源文件。",
    ".mjs": "JavaScript 源文件。",
    ".cjs": "JavaScript 源文件。",
    ".jsx": "JavaScript 源文件。",
    ".ts": "TypeScript 源文件。",
    ".tsx": "TypeScript 源文件。",
    ".c": "C 源文件。",
    ".h": "C/C++ 头文件。",
    ".cpp": "C++ 源文件。",
    ".cc": "C++ 源文件。",
    ".hpp": "C++ 头文件。",
    ".cs": "C# 源文件。",
    ".go": "Go 源文件。",
    ".rs": "Rust 源文件。",
    ".rb": "Ruby 源文件。",
    ".php": "PHP 源文件。",
    ".swift": "Swift 源文件。",
    ".kt": "Kotlin 源文件。",
    ".json": "JSON 数据文件。",
    ".jsonl": "JSON Lines 数据文件。",
    ".toml": "TOML 配置文件。",
    ".yaml": "YAML 配置文件。",
    ".yml": "YAML 配置文件。",
    ".ini": "INI 配置文件。",
    ".cfg": "INI 配置文件。",
    ".xml": "XML 文件。",
    ".txt": "纯文本文件。",
    ".sh": "Shell 脚本。",
    ".bash": "Shell 脚本。",
    ".zsh": "Shell 脚本。",
    ".ps1": "PowerShell 脚本。",
    ".bat": "批处理脚本。",
    ".cmd": "批处理脚本。",
    ".css": "样式表。",
    ".scss": "样式表。",
    ".sass": "样式表。",
    ".html": "HTML 页面。",
    ".htm": "HTML 页面。",
    ".sql": "SQL 脚本。",
    ".lock": "依赖锁定文件。",
    ".csv": "CSV 数据文件。",
    ".ipynb": "Jupyter Notebook。",
    ".proto": "Protocol Buffers 定义文件。",
    ".graphql": "GraphQL 定义文件。",
    ".gql": "GraphQL 定义文件。",
    ".vue": "Vue 组件。",
    ".svelte": "Svelte 组件。",
}


def _file_role_hint(path: str) -> str:
    name = (path or "").rsplit("/", 1)[-1].lower()
    if not name:
        return ""
    if name in _FILE_ROLE_HINTS:
        return _FILE_ROLE_HINTS[name]
    if name.startswith("requirements") and name.endswith(".txt"):
        return "Python 依赖清单。"
    if name.startswith("readme") and name.rsplit(".", 1)[-1] in {"md", "rst", "txt"}:
        return "项目说明文档。"
    for suffix, hint in sorted(_FILE_SUFFIX_HINTS.items(), key=lambda item: -len(item[0])):
        if name.endswith(suffix):
            return hint
    return ""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _node_kind_label(kind: str) -> str:
    return {
        "project": "项目",
        "directory": "目录",
        "file": "文件",
        "function": "函数",
        "method": "方法",
        "class": "类",
    }.get(kind, kind)


def _format_arguments(args: ast.arguments) -> str:
    positional = [*getattr(args, "posonlyargs", []), *args.args]
    defaults = list(args.defaults)
    default_offset = len(positional) - len(defaults)
    parts: list[str] = []
    for index, arg in enumerate(positional):
        if arg.arg in {"self", "cls"}:
            continue
        text = f"`{arg.arg}`"
        if arg.annotation is not None:
            try:
                text += f"：`{ast.unparse(arg.annotation)}`"
            except Exception:
                pass
        if index >= default_offset:
            try:
                text += f" = `{_short(ast.unparse(defaults[index - default_offset]), 40)}`"
            except Exception:
                pass
        parts.append(text)
    if args.vararg is not None:
        parts.append(f"`*{args.vararg.arg}`")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        text = f"`{arg.arg}`"
        if arg.annotation is not None:
            try:
                text += f"：`{ast.unparse(arg.annotation)}`"
            except Exception:
                pass
        if default is not None:
            try:
                text += f" = `{_short(ast.unparse(default), 40)}`"
            except Exception:
                pass
        parts.append(text)
    if args.kwarg is not None:
        parts.append(f"`**{args.kwarg.arg}`")
    return "、".join(parts) if parts else "无显式输入"


def _return_facts(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[list[str], list[str], list[str]]:
    returns: list[str] = []
    raises: list[str] = []
    yields: list[str] = []

    def walk(item: ast.AST) -> None:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return
        if isinstance(item, ast.Return):
            returns.append(_short(ast.unparse(item.value) if item.value is not None else "None", 120))
        elif isinstance(item, ast.Raise):
            raises.append(_short(ast.unparse(item.exc) if item.exc is not None else "raise", 100))
        elif isinstance(item, ast.Yield):
            yields.append(_short(ast.unparse(item.value) if item.value is not None else "None", 80))
        for child in ast.iter_child_nodes(item):
            walk(child)

    for statement in node.body:
        walk(statement)
    return returns, raises, yields


def _format_steps(body: list[ast.stmt], offset: int) -> list[str]:
    steps: list[str] = []
    for statement in body:
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str):
            continue
        if len(steps) >= 8:
            break
        line = statement.lineno + offset
        if isinstance(statement, (ast.For, ast.AsyncFor)):
            steps.append(f"遍历 `{_short(ast.unparse(statement.iter), 70)}`（L{line}）")
        elif isinstance(statement, ast.If):
            steps.append(f"条件 `if {_short(ast.unparse(statement.test), 90)}`（L{line}）")
        elif isinstance(statement, ast.While):
            steps.append(f"当 `{_short(ast.unparse(statement.test), 80)}` 时循环（L{line}）")
        elif isinstance(statement, ast.Try):
            steps.append(f"异常处理（L{line}）")
        elif isinstance(statement, ast.Return):
            steps.append(f"返回 `{_short(ast.unparse(statement.value) if statement.value is not None else 'None', 100)}`（L{line}）")
        elif isinstance(statement, ast.Raise):
            steps.append(f"抛出 `{_short(ast.unparse(statement.exc) if statement.exc is not None else '异常', 80)}`（L{line}）")
        elif isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            target_text = "、".join(f"`{_short(ast.unparse(item), 45)}`" for item in targets)
            value = getattr(statement, "value", None)
            steps.append(
                f"更新 {target_text}"
                + (f" 为 `{_short(ast.unparse(value), 90)}`" if value is not None else "")
                + f"（L{line}）"
            )
        elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            steps.append(f"调用 `{_short(ast.unparse(statement.value), 110)}`（L{line}）")
        elif isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            steps.append(f"定义内部函数 `{statement.name}`（L{line}）")
        elif isinstance(statement, ast.ClassDef):
            steps.append(f"定义内部类 `{statement.name}`（L{line}）")
        elif isinstance(statement, (ast.With, ast.AsyncWith)):
            steps.append(f"在资源上下文中执行（L{line}）")
    return steps


class ExplanationService:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        manager: WorkspaceManager | None = None,
        graph_service: GraphService | None = None,
        llm: LLMClient | None = None,
    ):
        self.settings = settings or get_settings()
        self.manager = manager or WorkspaceManager(self.settings)
        self.graph_service = graph_service or GraphService(self.settings, self.manager)
        self.llm = llm or build_llm(self.settings)

    @property
    def available(self) -> bool:
        return bool(self.llm.available)

    def _cache_path(self, project_id: str) -> Path:
        return self.manager.get_project_root(project_id) / "cache" / "explanations.json"

    def _load_cache(self, project_id: str) -> dict[str, Any]:
        token = self.graph_service.get_index_token(project_id)
        path = self._cache_path(project_id)
        data = read_json(path, {})
        if (
            not isinstance(data, dict)
            or data.get("version") != _CACHE_VERSION
            or data.get("cache_token") != token
        ):
            return {
                "version": _CACHE_VERSION,
                "cache_token": token,
                "nodes": {},
                "flows": {},
            }
        data.setdefault("nodes", {})
        data.setdefault("flows", {})
        return data

    def _save_cache(self, project_id: str, cache: dict[str, Any]) -> None:
        write_json_atomic(self._cache_path(project_id), cache)

    def node_explanation(
        self,
        project_id: str,
        node_id: str,
        *,
        use_llm: bool = False,
        refresh: bool = False,
    ) -> dict[str, Any]:
        cache = self._load_cache(project_id)
        hit = cache["nodes"].get(node_id)
        if hit and not refresh and not use_llm:
            return {"text": hit["text"], "mode": hit.get("mode", "structured"), "cached": True}
        if hit and use_llm and hit.get("mode") == "llm" and not refresh:
            return {"text": hit["text"], "mode": "llm", "cached": True}
        detail = self.graph_service.get_node_detail(project_id, node_id)
        if detail is None:
            raise FileNotFoundError(f"找不到节点：{node_id}")
        bundle = load_index(project_id, self.settings)
        analysis = self.graph_service.get_python_analysis(project_id)
        sections, facts = self._describe_node(project_id, node_id, detail, bundle, analysis)
        structured = _render_sections(sections)
        text = structured
        mode = "structured"
        if use_llm and self.llm.available:
            refined = self._llm_node(project_id, node_id, detail, sections, facts)
            if refined and refined != structured:
                text = refined
                mode = "llm"
        cache["nodes"][node_id] = {"text": text, "mode": mode, "updated_at": _now()}
        self._save_cache(project_id, cache)
        return {"text": text, "mode": mode, "cached": False}

    def flow_explanation(
        self,
        project_id: str,
        flow_id: str,
        *,
        use_llm: bool = False,
        refresh: bool = False,
    ) -> dict[str, Any]:
        cache = self._load_cache(project_id)
        hit = cache["flows"].get(flow_id)
        if hit and not refresh and not use_llm:
            return {"text": hit["text"], "mode": hit.get("mode", "structured"), "cached": True}
        if hit and use_llm and hit.get("mode") == "llm" and not refresh:
            return {"text": hit["text"], "mode": "llm", "cached": True}
        flow = next(
            (item for item in self.graph_service.get_execution_flows(project_id) if item.flow_id == flow_id),
            None,
        )
        if flow is None:
            raise FileNotFoundError(f"找不到功能：{flow_id}")
        graph = self.graph_service.get_call_graph_for_flow(project_id, flow_id, depth=None)
        sections, facts = self._describe_flow(project_id, flow, graph)
        structured = _render_sections(sections)
        text = structured
        mode = "structured"
        if use_llm and self.llm.available:
            refined = self._llm_flow(flow, sections, facts)
            if refined and refined != structured:
                text = refined
                mode = "llm"
        cache["flows"][flow_id] = {"text": text, "mode": mode, "updated_at": _now()}
        self._save_cache(project_id, cache)
        return {"text": text, "mode": mode, "cached": False}

    def prewarm(self, project_id: str) -> dict[str, Any]:
        cache = self._load_cache(project_id)
        bundle = load_index(project_id, self.settings)
        analysis = self.graph_service.get_python_analysis(project_id)
        node_ids: list[str] = []
        architecture = self.graph_service.get_architecture_graph(project_id, depth=2)
        node_ids.extend(node.id for node in architecture.nodes)
        function_ids = {item["id"] for item in self.graph_service.get_functions(project_id)}
        class_ids = {
            f"symbol:{item.symbol_id}"
            for item in bundle.symbols
            if item.kind == "class"
        }
        node_ids.extend(sorted(function_ids | class_ids))
        node_ids = list(dict.fromkeys(node_ids))
        for node_id in node_ids:
            if node_id in cache["nodes"]:
                continue
            detail = self.graph_service.get_node_detail(project_id, node_id)
            if detail is None:
                continue
            sections, _facts = self._describe_node(project_id, node_id, detail, bundle, analysis)
            text = _render_sections(sections)
            cache["nodes"][node_id] = {"text": text, "mode": "structured", "updated_at": _now()}
        flow_count = 0
        for flow in self.graph_service.get_execution_flows(project_id):
            if flow.flow_id in cache["flows"]:
                flow_count += 1
                continue
            graph = self.graph_service.get_call_graph_for_flow(project_id, flow.flow_id, depth=None)
            sections, _facts = self._describe_flow(project_id, flow, graph)
            text = _render_sections(sections)
            cache["flows"][flow.flow_id] = {"text": text, "mode": "structured", "updated_at": _now()}
            flow_count += 1
        self._save_cache(project_id, cache)
        return {
            "node_count": len(node_ids),
            "flow_count": flow_count,
            "cached": True,
        }

    # ------------------------------------------------------------------ descriptions
    def _describe_node(
        self,
        project_id: str,
        node_id: str,
        detail: Any,
        bundle: IndexBundle,
        analysis: Any,
    ) -> tuple[list[tuple[str, list[str]]], dict[str, Any]]:
        kind = detail.kind
        if kind == "project":
            sections = self._describe_project(detail, bundle)
            return sections, {"kind": kind}
        if kind == "directory":
            sections = self._describe_directory(project_id, detail, bundle)
            return sections, {"kind": kind}
        if kind == "file":
            sections = self._describe_file(project_id, detail, bundle, analysis)
            return sections, {"kind": kind}
        if kind == "class":
            sections = self._describe_class(detail, bundle, analysis)
            return sections, {"kind": kind}
        sections = self._describe_function(project_id, detail, bundle, analysis)
        return sections, {"kind": kind}

    def _definition_groups(
        self,
        bundle: IndexBundle,
        prefix: str | None = None,
        *,
        limit_files: int = 10,
        names_per_file: int = 8,
    ) -> list[str]:
        grouped: dict[str, list[Any]] = {}
        for item in bundle.symbols:
            if item.kind not in {"function", "class"} or item.parent_symbol:
                continue
            path = item.file_path or ""
            if prefix is not None and not path.startswith(prefix):
                continue
            grouped.setdefault(path, []).append(item)
        if not grouped:
            return []
        kind_labels = {"function": "函数", "class": "类"}
        lines: list[str] = []
        files = sorted(grouped.items(), key=lambda pair: pair[0].lower())
        for path, items in files[:limit_files]:
            ordered = sorted(items, key=lambda item: (item.start_line or 0, item.name or ""))
            labels = [
                f"{kind_labels.get(str(item.kind), str(item.kind))} "
                f"`{item.qualified_name or item.name}`"
                for item in ordered[:names_per_file]
            ]
            if len(ordered) > names_per_file:
                labels.append(f"等 {len(ordered)} 个")
            lines.append(f"`{path or '（无路径）'}`：" + "、".join(labels))
        if len(files) > limit_files:
            lines.append(f"其余 {len(files) - limit_files} 个文件未列出。")
        return lines

    def _file_definition_items(self, top_functions: list[Any], top_classes: list[Any]) -> list[str]:
        items: list[str] = []
        for label, records, limit in (
            ("函数", top_functions, 20),
            ("类", top_classes, 12),
        ):
            ordered = sorted(records, key=lambda item: (item.start_line or 0, item.name or ""))
            for item in ordered[:limit]:
                description = f"：{_short(_doc(item.docstring), 100)}" if item.docstring else ""
                items.append(
                    f"{label} `{item.qualified_name or item.name}`{description} "
                    f"· L{item.start_line}–{item.end_line}"
                )
            if len(ordered) > limit:
                items.append(f"其余 {len(ordered) - limit} 个{label}未列出。")
        return items

    def _entry_items(
        self,
        entries: list[Any],
        *,
        include_path: bool = True,
    ) -> list[str]:
        result: list[str] = []
        for item in entries:
            name = item.name or item.kind or "入口"
            location = (
                f"`{item.path}:{item.line or '?'}`"
                if include_path
                else f"L{item.line or '?'}"
            )
            result.append(f"{location} · {name}（{item.kind}）")
        return result

    def _describe_project(self, detail: Any, bundle: IndexBundle) -> list[tuple[str, list[str]]]:
        metadata = detail.metadata or {}
        languages = [
            f"{display_name(name)}：{count} 个文件"
            for name, count in sorted(
                (bundle.manifest.languages or {}).items(), key=lambda item: -item[1]
            )
        ]
        top_dirs = [
            f"`{item}`" for item in (metadata.get("top_level_dirs") or [])[:20]
        ]
        entries = self._entry_items(bundle.manifest.entrypoints or [])
        return [
            (
                "作用",
                [
                    f"项目根目录；当前索引包含 {len(bundle.files)} 个文件、"
                    f"{len(bundle.symbols)} 个符号、{bundle.manifest.import_count} 条导入。"
                ],
            ),
            ("定义的函数或类", self._definition_groups(bundle)),
            ("语言构成", languages),
            ("顶层目录", top_dirs),
            ("入口 / 测试候选", _limit_items(entries, 10, "个候选")),
        ]

    def _describe_directory(self, project_id: str, detail: Any, bundle: IndexBundle) -> list[tuple[str, list[str]]]:
        metadata = detail.metadata or {}
        path = detail.file_path or detail.label
        prefix = (detail.file_path or "") + "/"
        direct = sorted(
            {
                _short(path[len(prefix):].split("/", 1)[0], 60)
                for path in (record.path for record in bundle.files)
                if path.startswith(prefix)
            }
        )
        entries = [
            item
            for item in (bundle.manifest.entrypoints or [])
            if str(getattr(item, "path", "") or "").startswith(prefix)
        ]
        return [
            (
                "作用",
                [
                    f"目录 `{path}`；直接包含 {metadata.get('child_count', 0)} 个子目录、"
                    f"{metadata.get('file_count', 0)} 个文件。"
                ],
            ),
            ("定义的函数或类", self._definition_groups(bundle, prefix)),
            ("直接子项", [f"`{item}`" for item in direct[:20]]),
            ("入口 / 测试候选", _limit_items(self._entry_items(entries), 10, "个候选")),
        ]

    def _describe_file(self, project_id: str, detail: Any, bundle: IndexBundle, analysis: Any) -> list[tuple[str, list[str]]]:
        path = detail.file_path or ""
        symbols = [item for item in bundle.symbols if item.file_path == path]
        module_doc = next(
            (item.docstring for item in symbols if item.kind == "module" and item.docstring),
            "",
        )
        top_classes = [
            item for item in symbols if item.kind == "class" and not item.parent_symbol
        ]
        top_functions = [
            item for item in symbols if item.kind == "function" and not item.parent_symbol
        ]
        role = _doc(module_doc)
        if not role:
            if top_functions or top_classes:
                parts = []
                if top_functions:
                    parts.append(f"{len(top_functions)} 个顶层函数")
                if top_classes:
                    parts.append(f"{len(top_classes)} 个顶层类")
                role = "定义 " + "、".join(parts) + "。"
            else:
                role = _file_role_hint(path)
        imports = [item for item in bundle.imports if item.source_file == path]
        import_items = [
            (
                f"内部：`{item.module or item.raw}` → `{item.resolved_path}`"
                if item.resolved_path
                else f"外部/未解析：`{item.module or item.raw}`"
            )
            for item in imports
        ]
        entries = [item for item in bundle.entrypoints if item.path == path]
        incoming = sorted(
            {item.source_file for item in bundle.imports if item.resolved_path == path}
        )
        return [
            ("作用", [role] if role else []),
            (
                "定义的函数或类",
                self._file_definition_items(top_functions, top_classes),
            ),
            ("导入", _limit_items(list(dict.fromkeys(import_items)), 20, "项导入")),
            (
                "入口 / 测试候选",
                _limit_items(self._entry_items(entries, include_path=False), 8, "个候选"),
            ),
            ("被导入", _limit_items([f"`{item}`" for item in incoming], 10, "个文件")),
        ]

    def _describe_class(self, detail: Any, bundle: IndexBundle, analysis: Any) -> list[tuple[str, list[str]]]:
        path = detail.file_path or ""
        name = detail.qualified_name or detail.label
        symbol = next(
            (item for item in bundle.symbols if item.kind == "class" and item.file_path == path and (item.qualified_name or item.name) == name),
            None,
        )
        members = [item for item in analysis.functions if item.file_path == path and item.class_name == (symbol.name if symbol else name.split(".")[-1])]
        doc = _doc(symbol.docstring if symbol else detail.docstring)
        if not doc:
            doc = f"类 `{name}`" + (f"，包含 {len(members)} 个方法。" if members else "。")
        signature = (
            [f"`{_short(symbol.signature, 220)}`"] if symbol and symbol.signature else []
        )
        method_items = [
            f"`{item.qualified_name or item.name}` · L{item.start_line}–{item.end_line}"
            for item in members[:30]
        ]
        return [
            ("作用", [doc] if doc else []),
            ("签名", signature),
            ("定义的方法", _limit_items(method_items, 30, "个方法")),
            (
                "位置",
                [
                    f"`{path}:{detail.start_line or '?'}–{detail.end_line or '?'}`"
                ]
                if path
                else [],
            ),
        ]

    def _describe_function(self, project_id: str, detail: Any, bundle: IndexBundle, analysis: Any) -> list[tuple[str, list[str]]]:
        path = detail.file_path or ""
        symbol_id = str(detail.id).removeprefix("symbol:")
        symbol = next((item for item in bundle.symbols if item.symbol_id == symbol_id), None)
        function = next((item for item in analysis.functions if item.symbol_id == symbol_id), None)
        source = ""
        if path:
            try:
                full = self.manager.working_access(project_id).read_text(path)
            except Exception:
                full = ""
            if full:
                lines = full.splitlines()
                start = max(1, detail.start_line or 1)
                end = min(len(lines), detail.end_line or start)
                source = "\n".join(lines[start - 1:end])
        fn_node = None
        if source:
            try:
                tree = ast.parse(textwrap.dedent(source))
                fn_node = next(
                    (node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))),
                    None,
                )
            except SyntaxError:
                fn_node = None
        doc = _doc((symbol.docstring if symbol and symbol.docstring else None) or detail.docstring)
        kind_label = "方法" if str(detail.kind) == "method" else "函数"
        inputs = _format_arguments(fn_node.args) if fn_node is not None else _format_inputs_from_info(function)
        output = self._function_output(fn_node, function, symbol)
        if fn_node is not None:
            steps = _format_steps(fn_node.body, (detail.start_line or 1) - 1)
        else:
            steps = []
        calls = self._direct_calls_report(analysis, symbol_id, bundle)
        role = f"{kind_label} `{detail.label}`：{doc}" if doc else ""
        if not role:
            purpose = f"{kind_label} `{detail.label}`"
            if fn_node is not None:
                purpose += f" 接收 {inputs}"
            purpose += f"；{output}。"
            role = purpose
        direct_calls = [
            f"`{item.get('label')}`（L{item.get('line')}）"
            for item in calls.get("resolved", [])
        ]
        unresolved_calls = [
            f"外部：`{_short(item, 70)}`" for item in calls.get("external", [])
        ] + [
            f"未解析：`{_short(item, 70)}`" for item in calls.get("unresolved", [])
        ]
        callers = self._caller_report(analysis, symbol_id, bundle)
        return [
            ("作用", [role] if role else []),
            ("输入", [inputs]),
            ("输出", [output]),
            ("处理", [str(item) for item in steps]),
            ("直接调用", _limit_items(direct_calls, 12, "个调用")),
            ("外部/未解析调用", _limit_items(unresolved_calls, 20, "个调用")),
            ("调用者", _limit_items(callers, 10, "个调用者")),
            (
                "位置",
                [
                    f"`{path}:{detail.start_line or '?'}–{detail.end_line or '?'}`"
                ]
                if path
                else [],
            ),
        ]

    def _function_output(self, node: Any, function: Any, symbol: Any) -> str:
        annotation = ""
        if node is not None and node.returns is not None:
            try:
                annotation = ast.unparse(node.returns)
            except Exception:
                annotation = ""
        if not annotation and function is not None:
            annotation = function.return_type or ""
        returns, raises, yields = _return_facts(node) if node is not None else ([], [], [])
        if yields:
            return "通过 `yield` 产生 " + "、".join(f"`{item}`" for item in yields[:4])
        if returns:
            head = f"标注返回 `{annotation}`；" if annotation else ""
            return head + "返回 " + "、".join(f"`{item}`" for item in returns[:4])
        if annotation:
            return f"标注返回 `{annotation}`；未发现显式 `return`"
        return "未发现显式 `return`"

    def _direct_calls_report(self, analysis: Any, symbol_id: str, bundle: IndexBundle) -> dict[str, list[Any]]:
        names = {item.symbol_id: item.qualified_name or item.name for item in bundle.symbols}
        resolved: list[dict[str, Any]] = []
        external: list[str] = []
        unresolved: list[str] = []
        for call in analysis.calls:
            if call.caller_id != symbol_id:
                continue
            if call.callee_id:
                resolved.append({"label": names.get(call.callee_id, call.callee_name) + "()", "line": call.line})
            elif call.resolution == "external":
                external.append(call.call_expression or call.callee_name)
            else:
                unresolved.append(call.call_expression or call.callee_name)
        return {"resolved": resolved, "external": external, "unresolved": unresolved}

    def _caller_report(self, analysis: Any, symbol_id: str, bundle: IndexBundle) -> list[str]:
        names = {item.symbol_id: (item.qualified_name or item.name) for item in bundle.symbols}
        result: list[str] = []
        seen: set[str] = set()
        for call in analysis.calls:
            if call.callee_id != symbol_id:
                continue
            value = f"`{names.get(call.caller_id, call.caller_id)}()`（L{call.line}）"
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def _describe_flow(self, project_id: str, flow: Any, graph: Any) -> tuple[list[tuple[str, list[str]]], dict[str, Any]]:
        entry = next((item for item in graph.nodes if item.id == flow.entry_symbol_id), None)
        entry_detail = (
            self.graph_service.get_node_detail(project_id, flow.entry_symbol_id)
            if getattr(flow, "entry_symbol_id", None)
            else None
        )
        module_doc = ""
        try:
            bundle = load_index(project_id, self.settings)
            module_doc = next(
                (
                    item.docstring or ""
                    for item in bundle.symbols
                    if item.file_path == flow.entry_path
                    and item.kind == "module"
                    and item.docstring
                ),
                "",
            )
        except Exception:
            module_doc = ""
        flow_doc = (
            _doc(getattr(entry_detail, "docstring", ""))
            or _doc(getattr(entry, "docstring", ""))
            or _doc(module_doc)
            or _doc(getattr(flow, "description", ""))
        )
        function_items = [
            flow_doc or f"以 `{flow.label}` 为入口的静态执行流程。"
        ]
        description = _doc(getattr(flow, "description", ""))
        if description and description != flow_doc:
            function_items.append(f"补充：{_short(description, 300)}")
        nodes = sorted(graph.nodes, key=lambda item: (item.start_line or 0, item.label))
        node_items = [f"`{item.label}`" for item in nodes]
        edge_items = [
            f"`{next((item.label for item in graph.nodes if item.id == edge.source), edge.source)}` → "
            f"`{next((item.label for item in graph.nodes if item.id == edge.target), edge.target)}`"
            for edge in graph.edges
        ]
        warning_items = [
            _short(item, 120) for item in (getattr(flow, "warnings", None) or [])
        ]
        entry_items = [
            f"`{flow.entry_path}:{flow.entry_line or '?'}`"
            + (f" · `{flow.entry_expression}`" if flow.entry_expression else "")
        ]
        sections = [
            ("功能", function_items),
            ("入口", entry_items),
            ("静态可达函数", _limit_items(node_items, 16, "个函数")),
            ("调用关系", _limit_items(edge_items, 12, "条关系")),
            ("注意", _limit_items(warning_items, 4, "条提示")),
        ]
        return sections, {"flow": flow.model_dump(mode="json")}

    # ------------------------------------------------------------------ LLM refinement
    @staticmethod
    def _replace_section(
        sections: list[tuple[str, list[str]]],
        heading: str,
        bullets: list[str],
    ) -> str:
        if not bullets:
            return _render_sections(sections)
        updated: list[tuple[str, list[str]]] = []
        replaced = False
        for title, items in sections:
            if title == heading and not replaced:
                updated.append((title, bullets))
                replaced = True
            else:
                updated.append((title, items))
        return _render_sections(updated) if replaced else _render_sections(sections)

    @staticmethod
    def _clean_role_lines(text: str, heading: str) -> list[str]:
        lines: list[str] = []
        heading_pattern = re.compile(r"^\*\*" + re.escape(heading) + r"\*\*\s*[：:]?\s*")
        for raw in (text or "").splitlines():
            line = raw.strip()
            if not line or line.startswith("```") or line.startswith("#"):
                continue
            line = re.sub(r"^[-*•]\s*", "", line)
            line = re.sub(r"^\d+[.、)]\s*", "", line)
            line = heading_pattern.sub("", line)
            line = re.sub(r"^" + re.escape(heading) + r"\s*[：:]\s*", "", line)
            line = line.strip()
            if not line or (line.startswith("**") and line.endswith("**")):
                continue
            lines.append(_short(line, 320))
            if len(lines) >= 3:
                break
        return lines

    def _llm_role_bullets(
        self,
        heading: str,
        payload: dict[str, Any],
        *,
        static_note: str = "",
    ) -> list[str]:
        messages = [
            {
                "role": "system",
                "content": (
                    "你是 RepoPilot 的代码讲解助理。你只改写给定节点的"
                    f"「{heading}」要点。只能依据结构事实和真实源码；"
                    "必须保留具体函数名、参数名、调用、返回值和行号；"
                    "不要编造，不要泛泛而谈，不要输出标题、Markdown 表格或代码块。"
                    f"{static_note}"
                    "只返回 1 至 3 条简洁中文要点，每条单独一行，不要带项目符号。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"只重写下面结构说明中的「{heading}」内容，其余小节保持原样。"
                    "不要重复列出下方已经逐项列出的内容，用 1 至 3 句概括即可。\n"
                    + json.dumps(payload, ensure_ascii=False)[:16000]
                ),
            },
        ]
        response = self.llm.chat(messages, temperature=0.15, max_tokens=400)
        return self._clean_role_lines(response.content or "", heading)

    def _llm_node(
        self,
        project_id: str,
        node_id: str,
        detail: Any,
        sections: list[tuple[str, list[str]]],
        facts: dict[str, Any],
    ) -> str:
        structured = _render_sections(sections)
        payload = {
            "node_id": node_id,
            "structured_explanation": structured,
            "facts": facts,
            "source": str(getattr(detail, "source", "") or "")[:5000],
        }
        bullets = self._llm_role_bullets("作用", payload)
        return self._replace_section(sections, "作用", bullets) if bullets else structured

    def _llm_flow(
        self,
        flow: Any,
        sections: list[tuple[str, list[str]]],
        facts: dict[str, Any],
    ) -> str:
        structured = _render_sections(sections)
        payload = {"flow": facts.get("flow"), "structured_explanation": structured}
        bullets = self._llm_role_bullets(
            "功能",
            payload,
            static_note="这是静态执行流程，不能把静态调用关系说成运行轨迹。",
        )
        return self._replace_section(sections, "功能", bullets) if bullets else structured


def _format_inputs_from_info(function: Any) -> str:
    if function is None or not function.parameters:
        return "无显式输入"
    parts = [f"`{item}`" for item in function.parameters if item not in {"self", "cls"}]
    return "、".join(parts) if parts else "无显式输入"
