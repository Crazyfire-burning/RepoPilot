"""Focused project Q&A used by the CodeAgent dialog.

The chat reuses the original index, graph service, and pre-generated
explanations.  It does not replace the repair CodeAgent; it only answers
questions about the project with evidence from the current selection,
matched symbols, graph flows, README, and the indexed file structure.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from repo_pilot.agents.common import extract_identifiers, file_hints
from repo_pilot.agents.llm import LLMClient, LLMError, build_llm
from repo_pilot.config import Settings, get_settings
from repo_pilot.indexing.index_builder import load_index
from repo_pilot.language.registry import display_name
from repo_pilot.services.explanation_service import ExplanationService
from repo_pilot.services.graph_service import GraphService
from repo_pilot.services.project_service import ProjectService
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_json, write_json_atomic


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ProjectChatService:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        manager: WorkspaceManager | None = None,
        project_service: ProjectService | None = None,
        graph_service: GraphService | None = None,
        explanation_service: ExplanationService | None = None,
        llm: LLMClient | None = None,
    ):
        self.settings = settings or get_settings()
        self.manager = manager or WorkspaceManager(self.settings)
        self.project_service = project_service or ProjectService(self.settings, self.manager)
        self.graph_service = graph_service or GraphService(self.settings, self.manager)
        self.explanation_service = explanation_service or ExplanationService(
            self.settings, manager=self.manager, graph_service=self.graph_service
        )
        self.llm = llm or build_llm(self.settings)

    def history_path(self, project_id: str) -> Path:
        return self.manager.get_project_root(project_id) / "chat" / "history.json"

    def load_history(self, project_id: str) -> list[dict[str, Any]]:
        data = read_json(self.history_path(project_id), [])
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    def _save_history(self, project_id: str, history: list[dict[str, Any]]) -> None:
        write_json_atomic(self.history_path(project_id), history[-60:])

    def ask(
        self,
        project_id: str,
        question: str,
        *,
        selected_node_id: str | None = None,
        selected_flow_id: str | None = None,
    ) -> dict[str, Any]:
        question = (question or "").strip()
        if not question:
            raise ValueError("问题不能为空")
        bundle = load_index(project_id, self.settings)
        analysis = self.graph_service.get_python_analysis(project_id)
        summary = self.project_service.get_summary(project_id)
        history = self.load_history(project_id)
        context = self._context(
            project_id,
            question,
            bundle,
            analysis,
            summary,
            selected_node_id=selected_node_id,
            selected_flow_id=selected_flow_id,
        )
        if self.llm.available:
            try:
                answer = self._ask_llm(question, context, history)
                mode = "llm"
            except (LLMError, Exception) as exc:
                answer = self._offline_answer(question, context)
                answer += f"\n\n> AI 精炼暂不可用（{type(exc).__name__}），以上来自索引、源码和预生成说明。"
                mode = "llm_fallback"
        else:
            answer = self._offline_answer(question, context)
            mode = "offline"
        history.extend(
            [
                {"role": "user", "content": question, "at": _now()},
                {"role": "assistant", "content": answer, "mode": mode, "at": _now()},
            ]
        )
        self._save_history(project_id, history)
        return {"answer": answer, "mode": mode, "history": history[-60:]}

    # ------------------------------------------------------------------ context
    def _context(
        self,
        project_id: str,
        question: str,
        bundle: Any,
        analysis: Any,
        summary: dict[str, Any],
        *,
        selected_node_id: str | None,
        selected_flow_id: str | None,
    ) -> dict[str, Any]:
        identifiers = [
            item
            for item in extract_identifiers(question, limit=12)
            if any(
                character.isascii() and (character.isalnum() or character in "_.$")
                for character in item
            )
        ][:8]
        hints = file_hints(question)
        node_cache: dict[str, Any] = {}
        hits: list[dict[str, Any]] = []

        def add_node(node_id: str | None, reason: str) -> None:
            if not node_id or node_id in node_cache:
                return
            detail = self.graph_service.get_node_detail(project_id, node_id)
            if detail is None:
                return
            try:
                explanation = self.explanation_service.node_explanation(project_id, node_id)["text"]
            except Exception:
                explanation = ""
            node_cache[node_id] = {
                "id": node_id,
                "label": detail.label,
                "kind": detail.kind,
                "path": detail.file_path,
                "start_line": detail.start_line,
                "end_line": detail.end_line,
                "signature": detail.signature,
                "explanation": explanation[:6000],
                "source": (detail.source or "")[:5000],
                "reason": reason,
            }

        if selected_node_id:
            add_node(selected_node_id, "当前选中节点")

        for identifier in identifiers:
            results = self.graph_service.search_nodes(project_id, identifier)
            for item in results[:5]:
                add_node(item.get("id"), f"问题中的标识符 {identifier}")
        for hint in hints:
            architecture = self.graph_service.get_architecture_graph(project_id)
            for node in architecture.nodes:
                if node.kind == "file" and (node.file_path or "").lower().endswith(hint.lower()):
                    add_node(node.id, f"问题中的文件 {hint}")

        hits = list(node_cache.values())
        flows: list[dict[str, Any]] = []
        selected_flow = None
        if selected_flow_id:
            selected_flow = next(
                (item for item in self.graph_service.get_execution_flows(project_id) if item.flow_id == selected_flow_id),
                None,
            )
        if selected_flow is not None:
            flows.append(self._flow_payload(project_id, selected_flow))
        else:
            # Put the primary entry flow in context when the question is about
            # entrypoints, execution, or call chains.
            keywords = ("入口", "流程", "调用", "运行", "执行", "控制")
            if any(word in question for word in keywords):
                candidates = [
                    item
                    for item in self.graph_service.get_execution_flows(project_id)
                    if item.resolution == "resolved" and item.entry_symbol_id
                ]
                primary = next(
                    (item for item in candidates if "main" in item.label.lower()),
                    candidates[0] if candidates else None,
                )
                if primary is not None:
                    flows.append(self._flow_payload(project_id, primary))

        paths = self._static_paths(question, identifiers, analysis, bundle)
        readme = self._readme(project_id, bundle)
        languages = "、".join(
            f"{display_name(key)} {value}"
            for key, value in sorted(
                (summary.get("languages") or {}).items(), key=lambda item: -item[1]
            )
        )
        top_symbols = [
            {
                "label": item.qualified_name or item.name,
                "kind": item.kind,
                "path": item.file_path,
                "line": item.start_line,
            }
            for item in bundle.symbols
            if item.kind in {"class", "function", "method", "interface", "struct", "enum"}
        ][:24]
        return {
            "project": {
                "name": summary.get("name"),
                "file_count": summary.get("file_count"),
                "code_file_count": summary.get("code_file_count"),
                "total_lines": summary.get("total_lines"),
                "languages": languages,
                "top_level_dirs": summary.get("top_level_dirs") or [],
                "entrypoints": summary.get("entrypoints") or [],
                "test_commands": summary.get("test_commands") or [],
            },
            "identifiers": identifiers,
            "hints": hints,
            "nodes": hits,
            "flows": flows,
            "static_paths": paths,
            "top_symbols": top_symbols,
            "readme": readme,
            "selected_node_id": selected_node_id,
            "selected_flow_id": selected_flow_id,
        }

    def _flow_payload(self, project_id: str, flow: Any) -> dict[str, Any]:
        try:
            explanation = self.explanation_service.flow_explanation(project_id, flow.flow_id)["text"]
        except Exception:
            explanation = ""
        return {
            "flow_id": flow.flow_id,
            "label": flow.label,
            "entry_kind": flow.entry_kind,
            "entry_path": flow.entry_path,
            "entry_line": flow.entry_line,
            "entry_expression": flow.entry_expression,
            "explanation": explanation[:6000],
        }

    def _readme(self, project_id: str, bundle: Any) -> str:
        candidates = [
            item.path
            for item in bundle.files
            if not item.is_binary
            and item.path.rsplit("/", 1)[-1].lower().startswith("readme")
        ]
        if not candidates:
            return ""
        try:
            return self.manager.working_access(project_id).read_text(sorted(candidates, key=len)[0])[:6000]
        except Exception:
            return ""

    def _static_paths(
        self, question: str, identifiers: list[str], analysis: Any, bundle: Any
    ) -> list[dict[str, Any]]:
        names: dict[str, str] = {}
        for symbol in bundle.symbols:
            for value in (symbol.name, symbol.qualified_name):
                if value:
                    names.setdefault(value, symbol.symbol_id)
        candidates: list[str] = []
        for item in identifiers:
            if item in names and item not in candidates:
                candidates.append(item)
        candidates.sort(key=lambda item: question.find(item) if question.find(item) >= 0 else 10**9)
        if len(candidates) < 2:
            return []
        source_name, target_name = candidates[0], candidates[-1]
        source_id, target_id = names[source_name], names[target_name]
        symbol_map = {item.symbol_id: item for item in bundle.symbols}
        adjacency: dict[str, list[str]] = {}
        for call in analysis.calls:
            if call.callee_id:
                adjacency.setdefault(call.caller_id, []).append(call.callee_id)
        queue: list[list[str]] = [[source_id]]
        seen = {source_id}
        found: list[str] | None = None
        while queue:
            path = queue.pop(0)
            if len(path) > 8:
                continue
            current = path[-1]
            for neighbor in sorted(set(adjacency.get(current, []))):
                if neighbor == target_id:
                    found = path + [neighbor]
                    break
                if neighbor in seen:
                    continue
                seen.add(neighbor)
                queue.append(path + [neighbor])
            if found:
                break
        if not found:
            return []
        return [
            {
                "from": source_name,
                "to": target_name,
                "chain": [
                    {
                        "label": symbol_map[item].qualified_name or symbol_map[item].name,
                        "path": symbol_map[item].file_path,
                        "line": symbol_map[item].start_line,
                    }
                    for item in found
                    if item in symbol_map
                ],
            }
        ]

    # ------------------------------------------------------------------ answers
    def _offline_answer(self, question: str, context: dict[str, Any]) -> str:
        project = context["project"]
        lines: list[str] = []
        nodes = context["nodes"]
        flows = context["flows"]
        if context.get("selected_node_id") and nodes:
            selected = next((item for item in nodes if item["id"] == context["selected_node_id"]), None)
            if selected:
                lines.append(
                    f"当前选中的是 `{selected['label']}`（{selected['kind']}，`{selected['path']}:{selected['start_line'] or '?'}`）。"
                )
        for node in nodes[:4]:
            heading = node["label"] + (f" · {node['kind']}" if node["kind"] not in {"function", "method"} else "")
            lines.append(f"### {heading}")
            if node.get("path"):
                lines.append(f"位置：`{node['path']}:{node['start_line'] or '?'}`")
            if node.get("explanation"):
                lines.append(node["explanation"])
            elif node.get("source"):
                lines.append("```text\n" + node["source"] + "\n```")
        for path in context.get("static_paths") or []:
            chain = " → ".join(f"`{item['label']}`" for item in path["chain"])
            lines.append(f"### 静态调用路径\n{chain}\n\n这是调用图上的可能路径，不代表某次运行的实际执行顺序。")
        for flow in flows[:2]:
            lines.append(f"### 功能 `{flow['label']}`")
            if flow.get("explanation"):
                lines.append(flow["explanation"])
        if not nodes and not flows:
            lines.append(f"## 项目概览：{project.get('name') or '当前项目'}")
            lines.append(
                f"- 文件 {project.get('file_count', 0)} 个（代码文件 {project.get('code_file_count', 0)} 个），"
                f"约 {project.get('total_lines', 0)} 行；语言：{project.get('languages') or '未识别'}。"
            )
            if project.get("top_level_dirs"):
                lines.append("- 顶层目录：" + "、".join(f"`{item}`" for item in project["top_level_dirs"][:16]))
            if project.get("entrypoints"):
                lines.append(
                    "- 入口候选："
                    + "、".join(
                        f"`{item.get('path')}:{item.get('line') or '?'}`"
                        for item in project["entrypoints"][:8]
                    )
                )
            if project.get("test_commands"):
                lines.append(
                    "- 登记测试/检查："
                    + "、".join(
                        f"`{item.get('label') or item.get('command_id')}`"
                        for item in project["test_commands"][:6]
                    )
                )
            symbols = context.get("top_symbols") or []
            if symbols:
                lines.append(
                    "- 主要符号："
                    + "、".join(
                        f"`{item['label']}`（`{item['path']}:{item['line']}`）"
                        for item in symbols[:12]
                    )
                )
        broad_question = not nodes and not flows
        asks_overview = any(
            word in question for word in ("项目", "做什么", "用途", "介绍", "概述", "模块")
        )
        if context.get("readme") and (broad_question or asks_overview):
            excerpt = " ".join(context["readme"].split())[:800]
            lines.append("\n### README 摘要\n" + excerpt)
        if context.get("identifiers"):
            missing = [item for item in context["identifiers"] if not any(
                item.lower() in (node.get("label") or "").lower()
                or item.lower() in (node.get("path") or "").lower()
                for node in nodes
            )]
            if missing:
                lines.append(
                    "\n> 问题中的这些标识符没有直接命中索引："
                    + "、".join(f"`{item}`" for item in missing[:6])
                    + "。以上回答基于可确认的结构信息。"
                )
        if not lines:
            lines.append("当前索引没有返回可确认的节点或流程；请尝试给出函数名、类名或文件名。")
        return "\n\n".join(lines)

    def _ask_llm(
        self,
        question: str,
        context: dict[str, Any],
        history: list[dict[str, Any]],
    ) -> str:
        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "你是 RepoPilot 的 CodeAgent，只能根据提供的项目上下文、真实源码和索引事实回答问题。"
                    "必须写出具体的函数名、参数名、文件路径或行号；不要用“处理数据”“完成任务”这类泛泛表述。"
                    "不要只回答“信息不足”：先回答可以确认的事实，再指出确实缺少哪项具体证据。"
                    "不要编造调用关系或运行结果。不要输出 Markdown 代码块之外的虚构源码。"
                ),
            }
        ]
        for item in history[-6:]:
            role = "assistant" if item.get("role") == "assistant" else "user"
            messages.append({"role": role, "content": str(item.get("content") or "")[:3000]})
        payload = json.dumps(context, ensure_ascii=False, default=str)
        messages.append(
            {
                "role": "user",
                "content": f"用户问题：{question}\n\n可用上下文（JSON）：\n{payload[:20000]}",
            }
        )
        response = self.llm.chat(messages, temperature=0.1, max_tokens=1400)
        answer = (response.content or "").strip()
        if not answer:
            raise LLMError("模型没有返回内容")
        return answer
