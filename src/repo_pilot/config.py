'RepoPilot 全局配置。\n\n所有路径与运行参数集中在这里，避免散落在 UI / Agent / 工具层。\n配置来源优先级：显式环境变量 > 项目根目录 .env > 内置默认值。\n'
from __future__ import annotations
_C='offline'
_B=False
_A=True
import os,sys
from dataclasses import dataclass,field
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv
APP_ROOT=Path(__file__).resolve().parents[2]
'RepoPilot 源码根目录（含 app.py）。'
load_dotenv(APP_ROOT/'.env',override=_B)
def _env_int(name:str,default:int)->int:
	try:return int(os.environ.get(name,'').strip()or default)
	except ValueError:return default
def _env_path(name:str,default:Path)->Path:
	raw=os.environ.get(name,'').strip()
	if not raw:return default
	return Path(raw).expanduser().resolve()
DEFAULT_IGNORED_DIRS:frozenset[str]=frozenset({'.git','.hg','.svn','.idea','.vscode','.vs','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.tox','.nox','.venv','venv','env','virtualenv','node_modules','bower_components','dist','build','target','out','bin','obj','.next','.nuxt','.gradle','.cache','coverage','htmlcov','.dart_tool','.terraform','site-packages'})
DEFAULT_IGNORED_FILES:frozenset[str]=frozenset({'.DS_Store','Thumbs.db','desktop.ini'})
DEFAULT_BINARY_EXTENSIONS:frozenset[str]=frozenset({'.png','.jpg','.jpeg','.gif','.bmp','.ico','.webp','.pdf','.zip','.gz','.tgz','.bz2','.xz','.7z','.rar','.jar','.war','.ear','.class','.pyc','.pyo','.pyd','.so','.dll','.dylib','.exe','.o','.a','.lib','.obj','.woff','.woff2','.ttf','.otf','.eot','.mp3','.mp4','.avi','.mov','.wav','.flac','.db','.sqlite','.sqlite3','.bin','.dat','.parquet','.npy','.npz','.pkl','.pickle','.h5','.onnx','.pt','.pth','.lockb'})
DEFAULT_ALLOWED_EXECUTABLES:frozenset[str]=frozenset({'python','python3','py','pytest','node','npm','npx','yarn','pnpm','java','javac','mvn','mvnw','gradle','gradlew','gcc','g++','clang','clang++','cmake','ctest','make','dotnet','go','cargo','rustc'})
DEFAULT_ENV_ALLOWLIST:tuple[str,...]=('PATH','PATHEXT','SYSTEMROOT','SYSTEMDRIVE','WINDIR','COMSPEC','TEMP','TMP','HOME','USERPROFILE','LANG','LC_ALL','JAVA_HOME','NODE_PATH','PYTHONPATH')
@dataclass(frozen=_A)
class Settings:
	'一次进程生命周期内使用的配置快照。';app_root:Path=field(default_factory=lambda:APP_ROOT);workspace_root:Path=field(default_factory=lambda:_env_path('REPOPILOT_HOME',APP_ROOT/'workspace'));max_files:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_FILES',5000));max_total_bytes:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_TOTAL_BYTES',209715200));max_file_bytes:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_FILE_BYTES',2097152));max_scan_depth:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_SCAN_DEPTH',30));max_tool_steps:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_TOOL_STEPS',8));max_repair_rounds:int=field(default_factory=lambda:_env_int('REPOPILOT_MAX_REPAIR_ROUNDS',2));test_timeout:int=field(default_factory=lambda:_env_int('REPOPILOT_TEST_TIMEOUT',120));test_output_limit:int=20000;llm_provider:str=field(default_factory=lambda:os.environ.get('REPOPILOT_LLM_PROVIDER','auto').strip().lower());llm_api_key:str=field(default_factory=lambda:(os.environ.get('REPOPILOT_LLM_API_KEY')or os.environ.get('DEEPSEEK_API_KEY')or os.environ.get('OPENAI_API_KEY')or'').strip());llm_base_url:str=field(default_factory=lambda:os.environ.get('REPOPILOT_LLM_BASE_URL','https://api.deepseek.com/v1').strip());llm_model:str=field(default_factory=lambda:os.environ.get('REPOPILOT_LLM_MODEL','deepseek-chat').strip());llm_timeout:int=field(default_factory=lambda:_env_int('REPOPILOT_LLM_TIMEOUT',90));ignored_dirs:frozenset[str]=DEFAULT_IGNORED_DIRS;ignored_files:frozenset[str]=DEFAULT_IGNORED_FILES;binary_extensions:frozenset[str]=DEFAULT_BINARY_EXTENSIONS;allowed_executables:frozenset[str]=DEFAULT_ALLOWED_EXECUTABLES;env_allowlist:tuple[str,...]=DEFAULT_ENV_ALLOWLIST
	@property
	def projects_dir(self)->Path:return self.workspace_root/'projects'
	@property
	def checkpoints_db(self)->Path:return self.workspace_root/'checkpoints.sqlite'
	@property
	def logs_dir(self)->Path:return self.workspace_root/'logs'
	@property
	def python_executable(self)->str:'当前解释器；测试命令优先使用它，避免 PATH 里选到别的 Python。';return sys.executable
	@property
	def llm_enabled(self)->bool:
		'是否真正调用远程模型。'
		if self.llm_provider==_C:return _B
		if self.llm_provider in{'openai','deepseek','compatible','auto'}:return bool(self.llm_api_key and self.llm_base_url and self.llm_model)
		return _B
	@property
	def effective_mode(self)->str:return'llm'if self.llm_enabled else _C
	def ensure_workspace(self)->None:self.projects_dir.mkdir(parents=_A,exist_ok=_A);self.logs_dir.mkdir(parents=_A,exist_ok=_A)
@lru_cache(maxsize=1)
def get_settings()->Settings:settings=Settings();settings.ensure_workspace();return settings
def reset_settings()->None:'测试或切换 REPOPILOT_HOME 后重建配置。';get_settings.cache_clear()