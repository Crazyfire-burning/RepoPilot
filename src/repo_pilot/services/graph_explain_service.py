"""GraphExplainService：只基于真实图谱/源码上下文做解释。"""

from __future__ import annotations

from typing import Any

from repo_pilot.agents.llm import LLMClient, LLMError, build_llm, compact_json
from repo_pilot.config import Settings, get_settings

SYSTEM_PROMPT = """你是 RepoPilot 的代码解释助手。
只能依据输入中提供的文件、符号、调用边、数据流事实和源码片段回答。
不得编造不存在的函数、文件、行号、调用关系或运行结果。
如果证据不足，明确说明无法确认。
回答必须区分：
1. 源码中明确存在的事实；
2. 静态分析推断；
3. 需要运行时验证的猜测。
尽量引用相对路径和行号，不要输出 Markdown 表格。"""


class GraphExplainService:
    def __init__(self, settings: Settings | None = None, llm: LLMClient | None = None):
        self.settings = settings or get_settings()
        self.llm = llm or build_llm(self.settings)

    @property
    def available(self) -> bool:
        return bool(self.llm.available)

    def explain_node(self, detail: dict[str, Any]) -> str:
        if not self.llm.available:
            return self._offline_node(detail)
        payload = {
            "node": {
                "label": detail.get("label"),
                "kind": detail.get("kind"),
                "file_path": detail.get("file_path"),
                "start_line": detail.get("start_line"),
                "end_line": detail.get("end_line"),
                "qualified_name": detail.get("qualified_name"),
                "signature": detail.get("signature"),
                "docstring": detail.get("docstring"),
            },
            "callers": detail.get("callers", [])[:8],
            "callees": detail.get("callees", [])[:8],
            "source_excerpt": detail.get("source", "")[:4000],
        }
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "解释这个节点在项目中的职责与直接上下游关系。\n\n" + compact_json(payload, limit=8000)},
        ]
        try:
            return self.llm.chat(messages, temperature=0.2, max_tokens=900).content.strip() or self._offline_node(detail)
        except LLMError as exc:
            return f"LLM 解释不可用：{exc}\n\n" + self._offline_node(detail)

    def explain_path(self, graph_context: dict[str, Any]) -> str:
        if not self.llm.available:
            return self._offline_path(graph_context)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "解释这条已解析的调用/数据流路径，说明每一步的证据和不确定性。\n\n" + compact_json(graph_context, limit=8000)},
        ]
        try:
            return self.llm.chat(messages, temperature=0.2, max_tokens=900).content.strip() or self._offline_path(graph_context)
        except LLMError as exc:
            return f"LLM 解释不可用：{exc}\n\n" + self._offline_path(graph_context)

    @staticmethod
    def _offline_node(detail: dict[str, Any]) -> str:
        label = detail.get("label", "")
        kind = detail.get("kind", "node")
        path = detail.get("file_path", "")
        line = detail.get("start_line") or ""
        location = f"{path}:{line}" if path else "未记录路径"
        parts = [f"**{label}**（{kind}）", f"位置：`{location}`"]
        if detail.get("signature"):
            parts.append(f"签名：`{detail['signature']}`")
        if detail.get("docstring"):
            parts.append(f"文档字符串：{detail['docstring'][:500]}")
        callers = detail.get("callers") or []
        callees = detail.get("callees") or []
        if callers:
            parts.append("直接调用者：" + "、".join(f"`{item.get('label')}`" for item in callers[:5]))
        if callees:
            parts.append("直接调用：" + "、".join(f"`{item.get('label')}`" for item in callees[:5]))
        parts.append("这是离线模板摘要；未调用 LLM，调用关系仅来自静态解析。")
        return "\n\n".join(parts)

    @staticmethod
    def _offline_path(graph_context: dict[str, Any]) -> str:
        nodes = graph_context.get("nodes") or []
        edges = graph_context.get("edges") or []
        labels = {node.get("id"): node.get("label") for node in nodes}
        lines = [f"**静态路径摘要** · {len(nodes)} 个节点 / {len(edges)} 条边"]
        for edge in edges[:12]:
            lines.append(f"- `{labels.get(edge.get('source'), edge.get('source'))}` → `{labels.get(edge.get('target'), edge.get('target'))}`（{edge.get('relation')}，{edge.get('file_path')}:{edge.get('line')}）")
        lines.append("未调用 LLM；以上只表示静态关系，不代表运行时轨迹。")
        return "\n".join(lines)
