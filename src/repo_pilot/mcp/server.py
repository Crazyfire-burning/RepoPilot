'独立 Repo MCP Server（stdio）。\n\n只暴露只读仓库工具，复用 Workspace / Index 服务，不复制实现，\n也不暴露 Patch 应用等写入能力，避免权限绕过。\n'
from __future__ import annotations
_J='end_line'
_I='start_line'
_H='json'
_G='path'
_F='count'
_E='items'
_D=True
_C='project_id'
_B='ok'
_A=None
import fnmatch
from pathlib import Path
from typing import Any
from mcp.server.mcpserver import MCPServer
from repo_pilot.config import get_settings
from repo_pilot.indexing.index_builder import build_project_summary,load_index
from repo_pilot.workspace.file_access import FileAccess
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata
mcp=MCPServer('RepoPilot Repo Server')
def _workspace()->WorkspaceManager:return WorkspaceManager(get_settings())
def _error(message:str)->dict[str,Any]:return{_B:False,'error':message}
def _access(project_id:str)->FileAccess:manager=_workspace();manager.get_project(project_id);return manager.working_access(project_id)
@mcp.tool()
def list_files(project_id:str,relative_dir:str='',recursive:bool=False)->dict[str,Any]:
	'列出项目中某个目录下的文件与子目录（只读）。'
	try:access=_access(project_id);items=access.list_dir(relative_dir or'',recursive=recursive);return{_B:_D,_C:project_id,'relative_dir':relative_dir or'.',_E:items[:500],_F:len(items)}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def read_file(project_id:str,relative_path:str,start_line:int=1,end_line:int|_A=_A)->dict[str,Any]:
	'读取工作副本中的文件内容，可限定起止行号（只读）。'
	try:access=_access(project_id);total_lines=access.line_count(relative_path);text=access.read_text(relative_path,start_line=start_line,end_line=end_line);return{_B:_D,_C:project_id,_G:relative_path,_I:max(1,start_line),_J:end_line or total_lines,'total_lines':total_lines,'content':text[:20000]}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def search_code(project_id:str,query:str,glob:str|_A=_A,max_results:int=30)->dict[str,Any]:
	'在项目文本文件中搜索字符串，返回路径与行号（只读）。'
	if not(query or'').strip():return _error('query 不能为空')
	try:
		access=_access(project_id);items:list[dict[str,Any]]=[]
		for(rel,path)in access.iter_files():
			if glob and not(fnmatch.fnmatch(rel,glob)or fnmatch.fnmatch(path.name,glob)):continue
			try:text=access.read_text(rel)
			except(OSError,ValueError):continue
			for(index,line)in enumerate(text.splitlines(),start=1):
				if query.lower()in line.lower():
					items.append({_G:rel,'line':index,'text':line[:300]})
					if len(items)>=max(1,min(max_results,200)):break
			if len(items)>=max(1,min(max_results,200)):break
		return{_B:_D,_C:project_id,'query':query,_E:items,_F:len(items)}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def get_project_summary(project_id:str)->dict[str,Any]:
	'获取项目语言统计、文件数、入口候选与索引概况（只读）。'
	try:manager=_workspace();metadata=read_project_metadata(manager.get_project_root(project_id));bundle=load_index(project_id);summary=build_project_summary(project_id,bundle,metadata);return{_B:_D,_C:project_id,'summary':summary.model_dump(mode=_H)}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def find_symbol(project_id:str,symbol_name:str,limit:int=20)->dict[str,Any]:
	'按名称查找类、函数、方法等符号定义位置（只读）。'
	try:bundle=load_index(project_id);matches=bundle.symbol_index.find(symbol_name,limit=max(1,min(limit,100)));return{_B:_D,_C:project_id,_E:[{'symbol_id':symbol.symbol_id,'name':symbol.name,'kind':symbol.kind,_G:symbol.file_path,_I:symbol.start_line,_J:symbol.end_line,'qualified_name':symbol.qualified_name,'signature':symbol.signature}for symbol in matches],_F:len(matches)}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def get_entrypoints(project_id:str)->dict[str,Any]:
	'获取项目入口候选列表（只读）。'
	try:bundle=load_index(project_id);return{_B:_D,_C:project_id,_E:[entry.model_dump(mode=_H)for entry in bundle.entrypoints[:50]],_F:len(bundle.entrypoints)}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
@mcp.tool()
def get_dependencies(project_id:str,path:str|_A=_A,module:str|_A=_A)->dict[str,Any]:
	'查询显式 import/include 依赖或被依赖关系（只读）。'
	try:
		bundle=load_index(project_id);index=bundle.relation_index
		if path:records=index.imports_of(path)
		elif module:records=index.module_usages(module)
		else:records=index.imports[:100]
		return{_B:_D,_C:project_id,_E:[record.model_dump(mode=_H)for record in records[:100]],_F:len(records),'statistics':index.statistics()}
	except Exception as exc:return _error(f"{type(exc).__name__}: {exc}")
def main()->_A:mcp.run(transport='stdio')
if __name__=='__main__':main()