"""Import-time analysis pipeline on top of the original RepoPilot services.

Flow:
  preliminary parse + registered checks
  -> if failed: RepairAgent/TestAgent in working copy (auto-approved)
  -> if still failed: repeat up to max_repair_rounds
  -> when passed: refresh graph data and prewarm node/flow explanations

The old TaskService approval gate stays intact for the standalone workbench;
this pipeline only auto-approves patches in the working copy, which is the
scope of the new import workflow.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Callable

from repo_pilot.config import Settings, get_settings
from repo_pilot.indexing.index_builder import IndexBundle, load_index
from repo_pilot.services.approval_service import ApprovalService
from repo_pilot.services.explanation_service import ExplanationService
from repo_pilot.services.graph_service import GraphService
from repo_pilot.services.project_service import ProjectService
from repo_pilot.services.report_service import ReportService
from repo_pilot.services.task_service import TaskService
from repo_pilot.tools.registry import ToolContext
from repo_pilot.tools.test_tools import run_tests
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_json, write_json_atomic

Progress = Callable[[str], None] | None

_TEST_STATUS_LABELS = {
    "passed": "通过",
    "failed": "未通过",
    "timeout": "超时",
    "error": "执行错误",
    "skipped": "未执行",
}


class AnalysisPipelineService:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        manager: WorkspaceManager | None = None,
        project_service: ProjectService | None = None,
        graph_service: GraphService | None = None,
        explanation_service: ExplanationService | None = None,
        report_service: ReportService | None = None,
    ):
        self.settings = settings or get_settings()
        self.manager = manager or WorkspaceManager(self.settings)
        self.project_service = project_service or ProjectService(self.settings, self.manager)
        self.graph_service = graph_service or GraphService(self.settings, self.manager)
        self.explanation_service = explanation_service or ExplanationService(
            self.settings, manager=self.manager, graph_service=self.graph_service
        )
        self.report_service = report_service or ReportService(self.settings, self.manager)

    # ------------------------------------------------------------------ state
    def state_path(self, project_id: str, subpath: str = "pipeline.json") -> Path:
        return self.manager.get_project_root(project_id) / "pipeline" / subpath

    def load_state(self, project_id: str) -> dict[str, Any] | None:
        data = read_json(self.state_path(project_id), None)
        return data if isinstance(data, dict) else None

    def _save_state(self, project_id: str, state: dict[str, Any]) -> None:
        write_json_atomic(self.state_path(project_id), state)

    def load_artifact(self, project_id: str, relative_path: str, *, max_chars: int = 120000) -> dict[str, Any]:
        root = self.manager.get_project_root(project_id).resolve()
        target = (root / relative_path).resolve()
        if root != target and root not in target.parents:
            raise ValueError(f"非法工件路径：{relative_path}")
        if not target.is_file():
            raise FileNotFoundError(relative_path)
        data = target.read_bytes()
        if b"\x00" in data[:4000]:
            return {"path": relative_path, "binary": True, "content": "二进制文件，不展示内容。", "truncated": False}
        text = data.decode("utf-8", errors="replace")
        truncated = len(text) > max_chars
        return {
            "path": relative_path,
            "binary": False,
            "content": text[:max_chars],
            "truncated": truncated,
            "chars": len(text),
        }

    # ------------------------------------------------------------------ public run
    def run(
        self,
        project_id: str,
        *,
        max_rounds: int | None = None,
        auto_repair: bool = True,
        progress: Progress = None,
    ) -> dict[str, Any]:
        max_rounds = max(1, int(max_rounds or self.settings.max_repair_rounds or 1))
        state: dict[str, Any] = {
            "project_id": project_id,
            "status": "running",
            "required_repair": False,
            "initial_analysis_failed": False,
            "analysis_passed": False,
            "further_analysis_complete": False,
            "max_rounds": max_rounds,
            "rounds": [],
            "messages": [],
            "last_verified_run_id": None,
            "created_at": _now(),
            "updated_at": _now(),
        }
        self._save_state(project_id, state)
        try:
            for round_number in range(1, max_rounds + 1):
                if progress:
                    progress(f"第 {round_number} 轮初步解析：刷新索引并检查结构、测试与编译...")
                preliminary = self._preliminary(project_id, round_number)
                round_record: dict[str, Any] = {"round": round_number, "preliminary": preliminary}
                state["rounds"].append(round_record)
                if round_number == 1:
                    state["initial_analysis_failed"] = not preliminary["passed"]
                state["messages"].append(self._preliminary_message(project_id, round_number, preliminary))
                self._save_state(project_id, state)
                if preliminary["passed"]:
                    state["status"] = "passed"
                    self._further(project_id, state, round_record, max_rounds, progress)
                    break

                state["required_repair"] = True
                if not auto_repair:
                    state["status"] = "failed"
                    state["messages"].append(
                        {
                            "role": "System",
                            "title": "初步解析未通过",
                            "text": "初步解析未通过，且本次未启用自动修复。",
                            "attachments": [],
                            "round": round_number,
                        }
                    )
                    break
                if progress:
                    progress(f"第 {round_number} 轮：初步解析未通过，交给 RepairAgent 生成并执行修复方案...")
                repair = self._repair(project_id, round_number, preliminary, progress)
                round_record["repair"] = repair
                state["messages"].extend(repair["messages"])
                if repair.get("run_id"):
                    state["last_verified_run_id"] = repair["run_id"] if repair.get("verified") else None
                self._save_state(project_id, state)
                if repair.get("verified"):
                    state["status"] = "repaired"
                    self._further(project_id, state, round_record, max_rounds, progress)
                    break
                if round_number >= max_rounds:
                    state["status"] = "max_rounds"
            else:
                state["status"] = "max_rounds"
            if not state.get("further_analysis_complete") and state["status"] in {"passed", "repaired"}:
                self._further(project_id, state, state["rounds"][-1], max_rounds, progress)
        except Exception as exc:
            state["status"] = "failed"
            state["error"] = f"{type(exc).__name__}: {exc}"
            state["messages"].append(
                {
                    "role": "System",
                    "title": "流水线中断",
                    "text": f"{type(exc).__name__}: {exc}",
                    "attachments": [],
                    "round": len(state["rounds"]),
                }
            )
            self._save_state(project_id, state)
        state["updated_at"] = _now()
        if state["status"] in {"passed", "repaired"}:
            state["analysis_passed"] = True
        self._save_state(project_id, state)
        return state

    # ------------------------------------------------------------------ preliminary
    def _preliminary(self, project_id: str, round_number: int) -> dict[str, Any]:
        self.project_service.reindex(project_id)
        bundle = load_index(project_id, self.settings)
        parse_failures = [
            item
            for item in bundle.diagnostics
            if item.severity == "error"
        ]
        round_dir = self.state_path(project_id, f"rounds/round-{round_number}")
        round_dir.mkdir(parents=True, exist_ok=True)
        working = self.manager.working_access(project_id)
        context = ToolContext(
            project_id=project_id,
            project_root=self.manager.get_project_root(project_id),
            working=working,
            source=self.manager.source_access(project_id),
            bundle=bundle,
            settings=self.settings,
            manager=self.manager,
            run_id=f"pipeline-{round_number}",
            run_dir=round_dir,
        )
        test_result = run_tests(context)
        test_status = str(test_result.get("status") or "skipped")
        test_commands = test_result.get("results") or []
        passed = not parse_failures and test_status in {"passed", "skipped"}
        summary = (
            f"{len(bundle.files)} 个文件、{len(bundle.symbols)} 个符号；"
            f"解析失败 {len(parse_failures)} 个；"
            f"测试/检查 {_TEST_STATUS_LABELS.get(test_status, test_status)}（{len(test_commands)} 个命令）"
        )
        report_path = self.state_path(project_id, f"rounds/round-{round_number}/preliminary_report.md")
        results_path = self.state_path(project_id, f"rounds/round-{round_number}/test_results.json")
        self._write_preliminary_report(report_path, round_number, passed, parse_failures, test_commands, summary)
        write_json_atomic(
            results_path,
            {
                "passed": passed,
                "summary": summary,
                "test_status": test_status,
                "parse_failures": [item.model_dump(mode="json") for item in parse_failures],
                "tests": test_commands,
            },
        )
        return {
            "passed": passed,
            "summary": summary,
            "test_status": test_status,
            "test_commands": test_commands,
            "parse_failures": [item.model_dump(mode="json") for item in parse_failures],
            "report_path": f"pipeline/rounds/round-{round_number}/preliminary_report.md",
            "test_results_path": f"pipeline/rounds/round-{round_number}/test_results.json",
        }

    def _preliminary_message(self, project_id: str, round_number: int, preliminary: dict[str, Any]) -> dict[str, Any]:
        if preliminary["passed"]:
            text = f"{preliminary['summary']}。结构检查与登记测试已通过。"
            title = f"初步解析 · 第 {round_number} 轮通过"
            attachments = _attachments(
                ("初步解析报告", "preliminary_report.md", preliminary["report_path"]),
                ("测试输出", "test_results.json", preliminary["test_results_path"]),
            )
        else:
            failures = preliminary.get("parse_failures") or []
            tests = preliminary.get("test_commands") or []
            parts = [preliminary["summary"]]
            for item in failures[:3]:
                parts.append(f"解析：{item.get('path')}:{item.get('line') or '?'} {item.get('message')}")
            for item in tests:
                if item.get("status") in {"failed", "error", "timeout"}:
                    text_tail = (item.get("stdout_tail") or item.get("stderr_tail") or "").strip().splitlines()
                    if text_tail:
                        parts.append(f"{item.get('label')}: {text_tail[-1]}")
            text = "\n".join(parts)
            title = f"初步解析 · 第 {round_number} 轮未通过"
            attachments = _attachments(
                ("初步解析报告", "preliminary_report.md", preliminary["report_path"]),
                ("测试输出", "test_results.json", preliminary["test_results_path"]),
            )
        return {
            "role": "CodeAgent",
            "title": title,
            "text": text,
            "attachments": attachments,
            "round": round_number,
        }

    def _write_preliminary_report(
        self,
        path: Path,
        round_number: int,
        passed: bool,
        parse_failures: list[Any],
        tests: list[dict[str, Any]],
        summary: str,
    ) -> None:
        lines = [
            f"# 初步解析报告 · 第 {round_number} 轮",
            "",
            f"- 结果：{'通过' if passed else '未通过'}",
            f"- 摘要：{summary}",
            f"- 解析失败：{len(parse_failures)}",
            "",
            "## 结构解析失败",
        ]
        if parse_failures:
            for item in parse_failures[:80]:
                lines.append(
                    f"- `{item.path}:{item.line or '?'}` [{item.severity}] {item.message}（{item.source}）"
                )
        else:
            lines.append("- 无。")
        lines.extend(["", "## 测试 / 检查结果"])
        if tests:
            for item in tests:
                status = item.get("status")
                lines.append(
                    f"- {item.get('label')}（`{item.get('command_id')}`）：{_TEST_STATUS_LABELS.get(status, status)}"
                    f" · 退出码 {item.get('exit_code') if item.get('exit_code') is not None else '—'}"
                    f" · {item.get('status')}"
                )
                tail = (item.get("stdout_tail") or item.get("stderr_tail") or "").strip()
                if tail:
                    lines.extend(["", "```text", tail[-4000:], "```", ""])
        else:
            lines.append("- 项目没有启用可执行的测试/检查命令。")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------ repair
    def _repair(
        self,
        project_id: str,
        round_number: int,
        preliminary: dict[str, Any],
        progress: Progress,
    ) -> dict[str, Any]:
        task_settings = replace(self.settings, max_repair_rounds=1)
        task_service = TaskService(
            task_settings,
            manager=self.manager,
            report_service=ReportService(task_settings, self.manager),
            approval_service=ApprovalService(task_settings, self.manager),
        )
        request = (
            "项目初步解析未通过。请定位并修复导致无法运行或测试失败的问题，"
            "修复后验证项目登记的测试与编译检查。\n\n"
            + str(preliminary.get("summary") or "")
            + "\n"
            + "\n".join(
                f"解析：{item.get('path')}:{item.get('line') or '?'} {item.get('message')}"
                for item in (preliminary.get("parse_failures") or [])[:4]
            )
        )
        messages: list[dict[str, Any]] = []
        approvals = 0
        result = task_service.start_run(
            project_id,
            request,
            task_type="bug_fix",
            use_mcp=False,
            on_progress=(lambda node: progress(f"RepairAgent 正在执行节点：{node}")) if progress else None,
        )
        while result.get("awaiting_approval") and approvals < 8:
            task = result.get("task") or {}
            run_id = task.get("run_id")
            if not run_id:
                break
            if progress:
                progress("已在 working 副本自动批准修复方案，TestAgent 正在运行真实测试...")
            approvals += 1
            result = task_service.resume_run(
                project_id,
                run_id,
                "approve",
                "自动修复流水线：批准 working 副本中的修复方案。",
                on_progress=(lambda node: progress(f"TestAgent / RepairAgent 正在执行节点：{node}")) if progress else None,
            )
        task = result.get("task") or {}
        run_id = task.get("run_id") or ((result.get("state") or {}).get("run_id"))
        detail = self.report_service.get_run_detail(project_id, run_id) if run_id else {}
        plan = (detail or {}).get("plan") or {}
        task_status = str(task.get("status") or "")
        verified = task_status == "validated"
        if run_id:
            files = [
                ("问题诊断", "issues.json", f"runs/{run_id}/issues.json"),
                ("修复方案", "repair_plan.json", f"runs/{run_id}/repair_plan.json"),
                ("Patch Diff", "patch.diff", f"runs/{run_id}/patch.diff"),
                ("TestAgent 预审查", "review_result.json", f"runs/{run_id}/review_result.json"),
            ]
            plan_text_parts: list[str] = []
            if plan.get("root_cause"):
                plan_text_parts.append(f"根因：{plan['root_cause']}")
            if plan.get("approach"):
                plan_text_parts.append(f"方案：{plan['approach']}")
            changes = plan.get("changes") or []
            if changes:
                plan_text_parts.append(
                    "修改：" + "、".join(f"`{item.get('path')}`" for item in changes[:8])
                )
            messages.append(
                {
                    "role": "RepairAgent",
                    "title": f"修复方案 · 第 {round_number} 轮",
                    "text": "\n".join(plan_text_parts) or "RepairAgent 已生成修复方案。",
                    "attachments": _attachments(*files),
                    "round": round_number,
                }
            )
            messages.append(
                {
                    "role": "System",
                    "title": "自动执行",
                    "text": "已自动批准并在工作副本中应用 RepairAgent 的方案；TestAgent 已运行项目登记的测试/检查。",
                    "attachments": [],
                    "round": round_number,
                }
            )
            validation = (detail or {}).get("validation") or {}
            validation_path = f"runs/{run_id}/validation_report.json"
            final_path = f"runs/{run_id}/final_report.md"
            tests_path = f"runs/{run_id}/test_commands.jsonl"
            test_summary = validation.get("summary") or ""
            test_status = validation.get("status") or "skipped"
            messages.append(
                {
                    "role": "TestAgent",
                    "title": f"测试结果 · 第 {round_number} 轮",
                    "text": (
                        f"{_TEST_STATUS_LABELS.get(test_status, test_status)}"
                        + (f"：{test_summary}" if test_summary else "")
                    ),
                    "attachments": _attachments(
                        ("测试验证报告", "validation_report.json", validation_path),
                        ("最终报告", "final_report.md", final_path),
                        ("测试命令记录", "test_commands.jsonl", tests_path),
                    ),
                    "round": round_number,
                }
            )
        if not verified:
            messages.append(
                {
                    "role": "System",
                    "title": f"第 {round_number} 轮修复未通过",
                    "text": (result.get("error") or f"RepairAgent/TestAgent 未能使测试通过（状态：{task_status}）。"),
                    "attachments": [],
                    "round": round_number,
                }
            )
        return {
            "run_id": run_id,
            "verified": verified,
            "status": task_status,
            "approvals": approvals,
            "messages": messages,
        }

    # ------------------------------------------------------------------ further analysis
    def _further(
        self,
        project_id: str,
        state: dict[str, Any],
        round_record: dict[str, Any],
        max_rounds: int,
        progress: Progress,
    ) -> None:
        if progress:
            progress("CodeAgent 进一步解析：刷新图数据，为视图预生成节点与功能说明...")
        bundle = load_index(project_id, self.settings)
        analysis = self.graph_service.get_architecture_graph(project_id, depth=2)
        funcs = self.graph_service.get_functions(project_id)
        flows = self.graph_service.get_execution_flows(project_id)
        warm = self.explanation_service.prewarm(project_id)
        report_path = self.state_path(project_id, f"rounds/round-{round_record.get('round', 1)}/further_analysis.md")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            "\n".join(
                [
                    f"# 进一步解析报告 · 第 {round_record.get('round', 1)} 轮",
                    "",
                    f"- 文件：{len(bundle.files)}",
                    f"- 符号：{len(bundle.symbols)}",
                    f"- 函数：{len(funcs)}",
                    f"- 入口候选 / 功能流程：{len(flows)}",
                    f"- 架构节点：{len(analysis.nodes)}",
                    f"- 预生成说明：{warm.get('node_count', 0)} 个节点、{warm.get('flow_count', 0)} 个功能",
                    "",
                    "节点说明已写入项目缓存；打开右侧讲解栏时直接读取预生成内容。",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        state["further_analysis_complete"] = True
        state["messages"].append(
            {
                "role": "CodeAgent",
                "title": f"进一步解析 · 第 {round_record.get('round', 1)} 轮完成",
                "text": (
                    f"已为视图准备数据：{len(bundle.files)} 个文件、{len(funcs)} 个函数、{len(flows)} 个功能流程；"
                    f"预生成 {warm.get('node_count', 0)} 个节点和 {warm.get('flow_count', 0)} 个功能说明。"
                ),
                "attachments": _attachments(
                    (
                        "进一步解析报告",
                        "further_analysis.md",
                        f"pipeline/rounds/round-{round_record.get('round', 1)}/further_analysis.md",
                    )
                ),
                "round": round_record.get("round", 1),
            }
        )
        round_record["further"] = {
            "node_count": warm.get("node_count", 0),
            "flow_count": warm.get("flow_count", 0),
            "report_path": f"pipeline/rounds/round-{round_record.get('round', 1)}/further_analysis.md",
        }


def _now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _attachments(*items: tuple[str, str, str]) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for label, name, path in items:
        # The UI checks existence when the file is clicked; keep the metadata
        # even for optional artifacts so users can see what the run produced.
        result.append({"label": label, "name": name, "path": path})
    return result
