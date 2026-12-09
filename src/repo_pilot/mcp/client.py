'RepoPilot MCP Client：启动/连接本地 Repo MCP Server，发现并调用工具。\n\n使用后台事件循环线程维持 stdio 会话，向上层提供同步接口，\n这样 LangGraph 同步节点与 Streamlit 页面都能直接调用。\n'
from __future__ import annotations
_N='MCP 会话尚未就绪'
_M='parameters'
_L='description'
_K='MCPClient'
_J='mcp'
_I='source'
_H='object'
_G='type'
_F='tool'
_E='properties'
_D=False
_C='project_id'
_B='ok'
_A=None
import asyncio,json,threading
from pathlib import Path
from typing import Any
from repo_pilot.config import Settings,get_settings
from repo_pilot.tools.registry import ToolContext,ToolRegistry,ToolSpec
from repo_pilot.utils.logging import get_logger
logger=get_logger('mcp.client')
class MCPError(Exception):0
class MCPClient:
	'同步 MCP 会话封装。'
	def __init__(self,settings:Settings|_A=_A,*,timeout:int=120)->_A:self.settings=settings or get_settings();self.timeout=timeout;(self._loop):asyncio.AbstractEventLoop|_A=_A;(self._thread):threading.Thread|_A=_A;self._ready=threading.Event();(self._stop):asyncio.Event|_A=_A;(self._error):str|_A=_A;(self._session):Any=_A;(self._tools):list[dict[str,Any]]=[]
	def start(self,timeout:float=6e1)->_K:
		if self._thread and self._thread.is_alive():return self
		self._thread=threading.Thread(target=self._thread_main,name='repopilot-mcp',daemon=True);self._thread.start()
		if not self._ready.wait(timeout):raise MCPError(f"MCP Server 启动超时（{timeout}s）")
		if self._error:raise MCPError(self._error)
		return self
	def _thread_main(self)->_A:
		loop=asyncio.new_event_loop();self._loop=loop;asyncio.set_event_loop(loop)
		try:loop.run_until_complete(self._main())
		except Exception as exc:self._error=f"{type(exc).__name__}: {exc}";self._ready.set();logger.exception('MCP 会话异常')
		finally:loop.close()
	async def _main(self)->_A:
		A='PYTHONPATH';from mcp import ClientSession,StdioServerParameters;from mcp.client.stdio import stdio_client;import os,sys;env=os.environ.copy();env['REPOPILOT_HOME']=str(self.settings.workspace_root);src_path=str(self.settings.app_root/'src');env[A]=src_path+(os.pathsep+env[A]if env.get(A)else'');env['PYTHONIOENCODING']='utf-8';params=StdioServerParameters(command=sys.executable,args=['-m','repo_pilot.mcp.server'],env=env);self._stop=asyncio.Event()
		async with stdio_client(params)as(read,write):
			async with ClientSession(read,write)as session:await session.initialize();self._session=session;tools=await session.list_tools();self._tools=[{'name':tool.name,_L:tool.description or'',_M:getattr(tool,'input_schema',_A)or getattr(tool,'inputSchema',_A)or{_G:_H,_E:{}}}for tool in tools.tools];self._ready.set();await self._stop.wait();self._session=_A
	def close(self)->_A:
		if self._loop and self._stop and not self._loop.is_closed():
			try:self._loop.call_soon_threadsafe(self._stop.set)
			except RuntimeError:0
		if self._thread and self._thread.is_alive():self._thread.join(timeout=10)
		self._thread=_A
	def __enter__(self)->_K:return self.start()
	def __exit__(self,exc_type,exc,tb)->_A:self.close()
	def list_tools(self)->list[dict[str,Any]]:
		if not self._tools:raise MCPError(_N)
		return list(self._tools)
	def call(self,name:str,arguments:dict[str,Any]|_A=_A)->dict[str,Any]:
		if self._loop is _A or self._session is _A:raise MCPError(_N)
		future=asyncio.run_coroutine_threadsafe(self._call_async(name,arguments or{}),self._loop)
		try:return future.result(timeout=self.timeout)
		except Exception as exc:raise MCPError(f"MCP 工具调用失败：{type(exc).__name__}: {exc}")from exc
	async def _call_async(self,name:str,arguments:dict[str,Any])->dict[str,Any]:
		A='content';result=await self._session.call_tool(name,arguments);structured=getattr(result,'structured_content',_A)or getattr(result,'structuredContent',_A);texts=[]
		for item in getattr(result,A,[])or[]:
			text=getattr(item,'text',_A)
			if text:texts.append(text)
		if getattr(result,'is_error',_D)or getattr(result,'isError',_D):return{_B:_D,'error':'\n'.join(texts)[:2000]or'MCP 工具返回错误',_I:_J}
		if isinstance(structured,dict):payload=structured
		else:
			payload={}
			for text in texts:
				try:
					loaded=json.loads(text)
					if isinstance(loaded,dict):payload=loaded;break
				except json.JSONDecodeError:continue
			if not payload:payload={_B:True,A:'\n'.join(texts)}
		payload.setdefault(_B,True);payload[_I]=_J;return payload
def build_mcp_registry(context:ToolContext,client:MCPClient,*,run_dir:Path|_A=_A)->ToolRegistry:
	'把 MCP Server 的工具发现结果适配为本地 ToolRegistry。';A='required';tools=client.list_tools();registry=ToolRegistry(context)
	for tool in tools:
		name=tool['name'];schema=tool.get(_M)or{_G:_H,_E:{}};properties=dict(schema.get(_E)or{});properties.pop(_C,_A);required=[item for item in schema.get(A)or[]if item!=_C];parameters={_G:_H,_E:properties,A:required}
		def make_handler(tool_name:str):
			def handler(_context:ToolContext,**kwargs:Any)->dict[str,Any]:
				result=client.call(tool_name,{_C:context.project_id,**kwargs})
				if run_dir:_log_mcp_call(run_dir,tool_name,kwargs,result)
				return result
			return handler
		registry.register(ToolSpec(name=name,description=tool.get(_L)or f"MCP 工具 {name}",parameters=parameters,handler=make_handler(name),permission='read'))
	return registry
def _log_mcp_call(run_dir:Path,tool:str,arguments:dict[str,Any],result:dict[str,Any])->_A:
	path=Path(run_dir)/'mcp_calls.jsonl'
	try:
		with path.open('a',encoding='utf-8')as handle:handle.write(json.dumps({_F:tool,'args':arguments,_B:result.get(_B),_I:_J},ensure_ascii=_D)+'\n')
	except OSError:0
def mcp_selftest(project_id:str,settings:Settings|_A=_A)->dict[str,Any]:
	'工具发现 + 调用演示，供界面与 CLI 使用。';F='list_files';E='find_symbol';D='get_project_summary';C='tools';B='result';A='calls';settings=settings or get_settings();result:dict[str,Any]={_B:_D,C:[],A:[]};client=MCPClient(settings)
	try:client.start();tools=client.list_tools();result[C]=tools;summary=client.call(D,{_C:project_id});result[A].append({_F:D,_B:summary.get(_B),B:summary});symbols=client.call(E,{_C:project_id,'symbol_name':'main','limit':5});result[A].append({_F:E,_B:symbols.get(_B),B:symbols});files=client.call(F,{_C:project_id,'relative_dir':''});result[A].append({_F:F,_B:files.get(_B),B:files});result[_B]=all(call[_B]for call in result[A])
	finally:client.close()
	return result