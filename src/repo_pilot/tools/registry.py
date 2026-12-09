'工具注册表：统一 schema、权限、调用日志与结构化输出。\n\nAgent 不直接读文件或执行命令，只能通过这里注册的工具。\n'
from __future__ import annotations
_K='parameters'
_J='description'
_I='args'
_H='source'
_G='tool'
_F='error'
_E='project_id'
_D='warnings'
_C='permission'
_B='ok'
_A=None
import json
from dataclasses import dataclass,field
from pathlib import Path
from typing import Any,Callable
from repo_pilot.config import Settings
from repo_pilot.indexing.index_builder import IndexBundle
from repo_pilot.services.approval_service import ApprovalService
from repo_pilot.utils.logging import EventLogger,jsonable,get_logger
from repo_pilot.workspace.file_access import FileAccess
from repo_pilot.workspace.manager import WorkspaceManager
logger=get_logger('tools')
ToolHandler=Callable[...,dict[str,Any]]
@dataclass
class ToolContext:project_id:str;project_root:Path;working:FileAccess;source:FileAccess;bundle:IndexBundle;settings:Settings;manager:WorkspaceManager;run_id:str|_A=_A;run_dir:Path|_A=_A;event_logger:EventLogger|_A=_A;approval_service:ApprovalService|_A=_A;user_request:str='';tool_source:str='local';extra:dict[str,Any]=field(default_factory=dict)
@dataclass
class ToolSpec:
	name:str;description:str;parameters:dict[str,Any];handler:ToolHandler;permission:str='read'
	def to_openai_schema(self)->dict[str,Any]:A='function';return{'type':A,A:{'name':self.name,_J:self.description,_K:self.parameters}}
	def describe(self)->dict[str,Any]:return{'name':self.name,_J:self.description,_C:self.permission,_K:self.parameters}
def ok(context:ToolContext,**payload:Any)->dict[str,Any]:return{_B:True,_E:context.project_id,_D:payload.pop(_D,[]),**payload}
def fail(context:ToolContext,message:str,*,code:str='invalid_argument')->dict[str,Any]:return{_B:False,_E:context.project_id,_F:message,'error_code':code,_D:[]}
class ToolRegistry:
	def __init__(self,context:ToolContext)->_A:self.context=context;(self._tools):dict[str,ToolSpec]={}
	def register(self,spec:ToolSpec)->_A:self._tools[spec.name]=spec
	def register_defaults(self)->'ToolRegistry':
		from repo_pilot.tools import code_tools,git_tools,patch_tools,test_tools,workspace_tools
		for module in(workspace_tools,code_tools,git_tools,test_tools,patch_tools):
			for spec in module.TOOLS:self.register(spec)
		return self
	@property
	def names(self)->list[str]:return sorted(self._tools)
	def get(self,name:str)->ToolSpec|_A:return self._tools.get(name)
	def describe(self)->list[dict[str,Any]]:return[self._tools[name].describe()for name in self.names]
	def openai_tools(self)->list[dict[str,Any]]:return[self._tools[name].to_openai_schema()for name in self.names]
	def call(self,name:str,arguments:dict[str,Any]|_A=_A)->dict[str,Any]:
		arguments=dict(arguments or{});spec=self._tools.get(name)
		if spec is _A:return fail(self.context,f"未知工具：{name}",code='unknown_tool')
		self._log_call(name,arguments)
		try:
			result=spec.handler(self.context,**arguments)
			if not isinstance(result,dict):result={_B:True,'data':result}
			result.setdefault(_B,True);result.setdefault(_E,self.context.project_id);result.setdefault(_D,[]);result[_G]=name;result[_C]=spec.permission;result[_H]=self.context.tool_source;result[_I]=jsonable(arguments);self._log_result(name,result);return result
		except Exception as exc:logger.exception('工具调用失败：%s',name);result=fail(self.context,f"{type(exc).__name__}: {exc}",code='tool_error');result[_G]=name;result[_C]=spec.permission;result[_H]=self.context.tool_source;self._log_result(name,result);return result
	def _log_call(self,name:str,arguments:dict[str,Any])->_A:
		if self.context.event_logger:
			try:self.context.event_logger.tool_call(name,arguments,source=self.context.tool_source)
			except Exception:0
	def _log_result(self,name:str,result:dict[str,Any])->_A:
		if self.context.event_logger:
			try:self.context.event_logger.tool_result(name,result,source=self.context.tool_source)
			except Exception:0
		if self.context.run_dir:
			log_path=Path(self.context.run_dir)/'tool_calls.jsonl'
			try:
				record={_G:name,_H:self.context.tool_source,_C:result.get(_C),_I:jsonable(result.get(_I,{})),_B:result.get(_B),_F:result.get(_F)}
				with log_path.open('a',encoding='utf-8')as handle:handle.write(json.dumps(record,ensure_ascii=False)+'\n')
			except OSError:0