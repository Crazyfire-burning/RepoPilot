"""RuntimeDiagnosticService：低风险、确定性的运行环境预检查。

不安装依赖、不启动未知服务、不读取秘密值。
"""

from __future__ import annotations

import importlib.metadata
import re
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from repo_pilot.config import Settings, get_settings
from repo_pilot.indexing.index_builder import load_index
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata

_TRACEBACK_RE = re.compile(r'File "(?P<file>[^"]+)", line (?P<line>\d+)(?:, in (?P<function>[^\n]+))?')
_ERROR_RE = re.compile(r"^(?P<type>[A-Za-z_][\w.]*(?:Error|Exception)):\s*(?P<message>.*)$", re.MULTILINE)
_CONFIG_CANDIDATES = (".env", "pyproject.toml", "requirements.txt", "setup.cfg", "setup.py", "pytest.ini", "tox.ini", "CMakeLists.txt", "pom.xml", "package.json")


class RuntimeDiagnosticService:
    def __init__(self, settings: Settings | None = None, manager: WorkspaceManager | None = None):
        self.settings = settings or get_settings()
        self.manager = manager or WorkspaceManager(self.settings)

    def diagnose(self, project_id: str, *, user_log: str = "") -> dict[str, Any]:
        root = self.manager.get_working_dir(project_id)
        metadata = read_project_metadata(self.manager.get_project_root(project_id))
        declared, source = self._declared_dependencies(root)
        installed: list[str] = []
        missing: list[str] = []
        for name in declared:
            try:
                importlib.metadata.version(name)
                installed.append(name)
            except importlib.metadata.PackageNotFoundError:
                missing.append(name)
        configs = [{"path": name, "present": (root / name).exists()} for name in _CONFIG_CANDIDATES]
        entrypoints = []
        try:
            bundle = load_index(project_id, self.settings)
            entrypoints = [item.model_dump(mode="json") for item in bundle.entrypoints[:12]]
        except Exception:
            pass
        traceback = self._parse_log(user_log)
        warnings: list[str] = []
        if missing:
            warnings.append(f"缺少已声明依赖：{', '.join(missing[:8])}；请确认是否已安装，不要自动执行未知安装脚本。")
        if not any(item["present"] for item in configs):
            warnings.append("未发现常见依赖/配置文件；可能是纯脚本项目。")
        checks = [
            {"name": "Python 解释器", "status": "passed", "detail": f"Python {sys.version.split()[0]}（{sys.executable}）", "evidence": "sys.version"},
            {"name": "依赖声明", "status": "passed" if declared else "warning", "detail": f"{len(declared)} 个声明依赖，来源：{source or '未发现'}", "evidence": source or ""},
            {"name": "依赖安装状态", "status": "passed" if not missing else "warning", "detail": "全部可导入" if not missing else f"缺少 {len(missing)} 个：{', '.join(missing[:8])}", "evidence": "importlib.metadata"},
            {"name": "配置/入口文件", "status": "passed" if any(item["present"] for item in configs) else "warning", "detail": f"{sum(item['present'] for item in configs)} 个常见配置文件存在", "evidence": "working/"},
            {"name": "测试命令", "status": "passed" if metadata.validation_commands else "warning", "detail": f"{len(metadata.validation_commands)} 个已登记命令", "evidence": "project metadata"},
        ]
        if traceback:
            checks.append({"name": "用户错误日志", "status": "warning", "detail": f"识别到 {traceback.get('error_type') or '异常'}，位置 {traceback.get('file') or '未知'}:{traceback.get('line') or '?'}", "evidence": "用户粘贴日志"})
        return {
            "project_id": project_id,
            "python": {"version": sys.version.split()[0], "executable": sys.executable},
            "dependencies": {"declared": declared, "source": source, "installed": installed, "missing": missing},
            "configs": configs,
            "entrypoints": entrypoints,
            "test_commands": [item.model_dump(mode="json") for item in metadata.validation_commands],
            "user_log": traceback,
            "checks": checks,
            "warnings": warnings,
            "blocked": bool(missing),
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    def _declared_dependencies(self, root: Path) -> tuple[list[str], str]:
        pyproject = root / "pyproject.toml"
        if pyproject.exists():
            try:
                data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
                deps = data.get("project", {}).get("dependencies") or []
                names = [self._name(item) for item in deps]
                return [item for item in names if item], "pyproject.toml"
            except (OSError, tomllib.TOMLDecodeError, ValueError):
                pass
        requirements = root / "requirements.txt"
        if requirements.exists():
            try:
                names = []
                for line in requirements.read_text(encoding="utf-8").splitlines():
                    line = line.split("#", 1)[0].strip()
                    if line:
                        names.append(self._name(line))
                return [item for item in names if item], "requirements.txt"
            except OSError:
                pass
        return [], ""

    @staticmethod
    def _name(spec: str) -> str:
        spec = spec.strip()
        if not spec or spec.startswith(("-", "git+", "http")):
            return ""
        return re.split(r"[<>=!~;\[\s]", spec, maxsplit=1)[0].strip()

    @staticmethod
    def _parse_log(log: str) -> dict[str, Any] | None:
        if not log or not log.strip():
            return None
        match = _TRACEBACK_RE.search(log)
        error = _ERROR_RE.search(log)
        if not match and not error:
            return None
        return {
            "file": match.group("file") if match else None,
            "line": int(match.group("line")) if match else None,
            "function": match.group("function").strip() if match and match.group("function") else None,
            "error_type": error.group("type") if error else None,
            "message": error.group("message").strip() if error else None,
        }
