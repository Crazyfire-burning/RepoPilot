'代码检索与符号理解工具。'
from __future__ import annotations
_X='最多返回条数'
_W='context_lines'
_V='required'
_U='qualified_name'
_T='symbol_id'
_S='module'
_R='dependents'
_Q='dependencies'
_P='language'
_O='limit'
_N='symbol_name'
_M='path'
_L='boolean'
_K='json'
_J='read'
_I='object'
_H='additionalProperties'
_G='properties'
_F='integer'
_E=False
_D='string'
_C='description'
_B=None
_A='type'
import fnmatch,re
from typing import Any
from repo_pilot.schemas.project import SymbolRecord
from repo_pilot.tools.registry import ToolContext,ToolSpec,fail,ok
from repo_pilot.utils.paths import PathSecurityError
MAX_RESULTS=200
def search_code(context:ToolContext,query:str,glob:str|_B=_B,use_regex:bool=_E,case_sensitive:bool=_E,max_results:int=40,context_lines:int=0,**_:Any)->dict[str,Any]:
	needle=(query or'').strip()
	if not needle:return fail(context,'query 不能为空')
	limit=max(1,min(int(max_results or 40),MAX_RESULTS));flags=0 if case_sensitive else re.IGNORECASE;pattern=_B
	if use_regex:
		try:pattern=re.compile(needle,flags)
		except re.error as exc:return fail(context,f"正则表达式无效：{exc}")
	else:literal=needle if case_sensitive else needle.lower()
	items:list[dict[str,Any]]=[];files_scanned=0;truncated=_E
	for(rel,path)in context.working.iter_files():
		if glob and not(fnmatch.fnmatch(rel,glob)or fnmatch.fnmatch(path.name,glob)):continue
		if path.suffix.lower()in context.settings.binary_extensions:continue
		try:text=context.working.read_text(rel)
		except(OSError,ValueError,UnicodeDecodeError):continue
		files_scanned+=1;lines=text.splitlines()
		for(index,line)in enumerate(lines,start=1):
			haystack=line if case_sensitive else line.lower();matched=bool(pattern.search(line))if pattern else literal in haystack
			if not matched:continue
			snippet=line.rstrip();item:dict[str,Any]={_M:rel,'line':index,'text':snippet[:400],_P:_language_of(context,rel)}
			if context_lines and context_lines>0:start=max(1,index-context_lines);end=min(len(lines),index+context_lines);item['context']='\n'.join(f"{number:>5} | {lines[number-1]}"for number in range(start,end+1))
			items.append(item)
			if len(items)>=limit:truncated=True;break
		if truncated:break
	return ok(context,query=query,items=items,count=len(items),files_scanned=files_scanned,truncated=truncated,regex=bool(use_regex),glob=glob)
def find_symbol(context:ToolContext,symbol_name:str,kind:str|_B=_B,exact:bool=_E,limit:int=30,**_:Any)->dict[str,Any]:
	if not(symbol_name or'').strip():return fail(context,'symbol_name 不能为空')
	matches=context.bundle.symbol_index.find(symbol_name,kind=kind,exact=bool(exact),limit=max(1,min(int(limit or 30),100)));return ok(context,query=symbol_name,items=[_symbol_item(symbol)for symbol in matches],count=len(matches),kinds=sorted({symbol.kind for symbol in matches}))
def get_symbol_context(context:ToolContext,symbol_id:str|_B=_B,symbol_name:str|_B=_B,qualified_name:str|_B=_B,context_lines:int=3,**_:Any)->dict[str,Any]:
	symbol:SymbolRecord|_B=_B
	if symbol_id:symbol=context.bundle.symbol_index.get(symbol_id)
	elif qualified_name:
		symbol=context.bundle.symbol_index.qualified(qualified_name)
		if symbol is _B:matches=context.bundle.symbol_index.find(qualified_name,exact=True,limit=5);symbol=matches[0]if matches else _B
	elif symbol_name:matches=context.bundle.symbol_index.find(symbol_name,limit=10);symbol=matches[0]if matches else _B
	if symbol is _B:return fail(context,'未找到符号，请先用 find_symbol 确认名称',code='not_found')
	padding=max(0,min(int(context_lines or 3),20));start=max(1,symbol.start_line-padding);end=symbol.end_line+padding
	try:content=context.working.read_text(symbol.file_path,start_line=start,end_line=end)
	except(OSError,ValueError,PathSecurityError)as exc:return fail(context,f"读取符号所在文件失败：{exc}",code='read_error')
	related_imports=[record.model_dump(mode=_K)for record in context.bundle.relation_index.imports_of(symbol.file_path)][:20];return ok(context,symbol=_symbol_item(symbol),start_line=start,end_line=end,content=content,content_truncated=len(content)>16000,imports=related_imports,note='行号来自索引；若文件在索引后被修改，请以重新读取的内容为准。')
def get_dependencies(context:ToolContext,path:str|_B=_B,module:str|_B=_B,direction:str=_Q,include_external:bool=True,limit:int=100,**_:Any)->dict[str,Any]:
	A='internal';index=context.bundle.relation_index;limit=max(1,min(int(limit or 100),300))
	if path:records=index.dependents_of(path)if direction==_R else index.imports_of(path);items=[record.model_dump(mode=_K)for record in records if include_external or record.resolution==A][:limit];return ok(context,path=path,direction=direction,items=items,count=len(items),statistics=index.statistics())
	if module:records=index.module_usages(module);items=[record.model_dump(mode=_K)for record in records if include_external or record.resolution==A][:limit];return ok(context,module=module,items=items,count=len(items),statistics=index.statistics())
	module_counts:dict[str,int]={}
	for record in index.imports:module_counts[record.module]=module_counts.get(record.module,0)+1
	top=sorted(module_counts.items(),key=lambda item:(-item[1],item[0]))[:30];return ok(context,items=[{_S:name,'count':count}for(name,count)in top],count=len(module_counts),statistics=index.statistics(),note='未指定 path/module，返回依赖模块频次概览。')
def get_entrypoints(context:ToolContext,limit:int=50,**_:Any)->dict[str,Any]:items=[entry.model_dump(mode=_K)for entry in context.bundle.entrypoints];return ok(context,items=items[:max(1,min(int(limit or 50),100))],count=len(items),note='入口为候选列表，置信度与识别规则一并返回，不保证唯一。')
def _language_of(context:ToolContext,rel_path:str)->str:
	for record in context.bundle.files:
		if record.path==rel_path:return record.language
	return'unknown'
def _symbol_item(symbol:SymbolRecord)->dict[str,Any]:return{_T:symbol.symbol_id,'name':symbol.name,'kind':symbol.kind,_P:symbol.language,_M:symbol.file_path,'start_line':symbol.start_line,'end_line':symbol.end_line,_U:symbol.qualified_name,'parent_symbol':symbol.parent_symbol,'signature':symbol.signature,'docstring':symbol.docstring,'is_entrypoint':symbol.is_entrypoint}
TOOLS:list[ToolSpec]=[ToolSpec(name='search_code',description='在项目文本文件中搜索字符串或正则，返回文件路径与行号。',parameters={_A:_I,_G:{'query':{_A:_D,_C:'要搜索的字符串或正则'},'glob':{_A:_D,_C:'可选 glob，如 *.py 或 src/**/*.java'},'use_regex':{_A:_L,_C:'是否按正则解释 query'},'case_sensitive':{_A:_L,_C:'是否区分大小写'},'max_results':{_A:_F,_C:'最多返回条数，默认 40'},_W:{_A:_F,_C:'每条命中附带上下文行数'}},_V:['query'],_H:_E},handler=search_code,permission=_J),ToolSpec(name='find_symbol',description='按名称查找类、函数、方法、接口等符号定义，返回路径与行号。',parameters={_A:_I,_G:{_N:{_A:_D,_C:'符号名称或部分名称'},'kind':{_A:_D,_C:'可选类型过滤，如 class/function/method'},'exact':{_A:_L,_C:'是否精确匹配'},_O:{_A:_F,_C:'最多返回条数，默认 30'}},_V:[_N],_H:_E},handler=find_symbol,permission=_J),ToolSpec(name='get_symbol_context',description='获取符号定义及其上下文源码，附带所在文件的显式依赖。',parameters={_A:_I,_G:{_T:{_A:_D,_C:'符号 ID（由 find_symbol 返回）'},_N:{_A:_D,_C:'符号名称'},_U:{_A:_D,_C:'限定名，如 UserService.login'},_W:{_A:_F,_C:'前后扩展行数，默认 3'}},_H:_E},handler=get_symbol_context,permission=_J),ToolSpec(name='get_dependencies',description='查询文件/模块的显式 import 或 include 依赖，支持查被依赖方。',parameters={_A:_I,_G:{_M:{_A:_D,_C:'文件相对路径'},_S:{_A:_D,_C:'模块名片段'},'direction':{_A:_D,'enum':[_Q,_R],_C:'查该文件的依赖，或谁依赖该文件'},'include_external':{_A:_L,_C:'是否包含外部依赖'},_O:{_A:_F,_C:_X}},_H:_E},handler=get_dependencies,permission=_J),ToolSpec(name='get_entrypoints',description='获取项目入口候选（脚本入口、main 方法、package.json 声明等）及置信度。',parameters={_A:_I,_G:{_O:{_A:_F,_C:_X}},_H:_E},handler=get_entrypoints,permission=_J)]