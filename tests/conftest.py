"""pytest 公共夹具：隔离 workspace、强制离线模式。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

FIXTURES = ROOT / "tests" / "fixtures"
DEMOS = ROOT / "demo_projects"


@pytest.fixture()
def isolated_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("REPOPILOT_HOME", str(tmp_path / "workspace"))
    monkeypatch.setenv("REPOPILOT_LLM_PROVIDER", "offline")
    monkeypatch.delenv("REPOPILOT_LLM_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("REPOPILOT_MAX_REPAIR_ROUNDS", "2")
    from repo_pilot.config import reset_settings

    reset_settings()
    yield tmp_path
    reset_settings()


@pytest.fixture()
def services(isolated_workspace):
    from repo_pilot.config import get_settings
    from repo_pilot.services.approval_service import ApprovalService
    from repo_pilot.services.project_service import ProjectService
    from repo_pilot.services.report_service import ReportService
    from repo_pilot.services.task_service import TaskService
    from repo_pilot.services.explanation_service import ExplanationService
    from repo_pilot.services.graph_service import GraphService
    from repo_pilot.services.pipeline_service import AnalysisPipelineService
    from repo_pilot.services.project_chat_service import ProjectChatService
    from repo_pilot.workspace.manager import WorkspaceManager

    settings = get_settings()
    manager = WorkspaceManager(settings)
    graph = GraphService(settings, manager)
    explanation = ExplanationService(settings, manager=manager, graph_service=graph)
    return {
        "settings": settings,
        "manager": manager,
        "project": ProjectService(settings, manager),
        "approval": ApprovalService(settings, manager),
        "report": ReportService(settings, manager),
        "task": TaskService(settings, manager),
        "graph": graph,
        "explanation": explanation,
        "pipeline": AnalysisPipelineService(
            settings,
            manager=manager,
            project_service=ProjectService(settings, manager),
            graph_service=graph,
            explanation_service=explanation,
            report_service=ReportService(settings, manager),
        ),
        "chat": ProjectChatService(
            settings,
            manager=manager,
            project_service=ProjectService(settings, manager),
            graph_service=graph,
            explanation_service=explanation,
        ),
    }


@pytest.fixture()
def import_demo(services):
    def _import(name: str, label: str | None = None):
        path = DEMOS / name
        return services["project"].import_local_directory(str(path), label or name)

    return _import


@pytest.fixture()
def import_fixture(services):
    def _import(name: str):
        path = FIXTURES / name
        return services["project"].import_local_directory(str(path), name)

    return _import
