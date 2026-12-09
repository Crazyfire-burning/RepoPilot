'Workspace 只读工具：项目概览、列目录、读文件。'
from __future__ import annotations
_L='relative_path'
_K='string'
_J='not_found'
_I='path_denied'
_H='integer'
_G='read'
_F='object'
_E='additionalProperties'
_D='properties'
_C=False
_B='description'
_A='type'
from typing import Any
from repo_pilot.indexing.index_builder import build_project_summary
from repo_pilot.schemas.project import ProjectMetadata
from repo_pilot.tools.registry import ToolContext,ToolSpec,fail,ok
from repo_pilot.utils.paths import PathSecurityError
from repo_pilot.workspace.metadata import read_project_metadata
MAX_READ_CHARS=16000
def get_project_summary(context:ToolContext,**_:Any)->dict[str,Any]:
	try:metadata=ProjectMetadata.model_validate(read_project_metadata(context.project_root))
	except FileNotFoundError:metadata=ProjectMetadata(project_id=context.project_id,name=context.project_id,created_at='',updated_at='')
	summary=build_project_summary(context.project_id,context.bundle,metadata);data=summary.model_dump(mode='json');data['languages_display']=_display_languages(summary.languages);data['symbol_kinds']=context.bundle.symbol_index.kinds();data['import_statistics']=context.bundle.relation_index.statistics();return ok(context,summary=data)
def list_files(context:ToolContext,relative_dir:str='',recursive:bool=_C,limit:int=200,**_:Any)->dict[str,Any]:
	limit=max(1,min(int(limit or 200),1000))
	try:entries=context.working.list_dir(relative_dir or'',recursive=bool(recursive))
	except PathSecurityError as exc:return fail(context,str(exc),code=_I)
	except(FileNotFoundError,NotADirectoryError):return fail(context,f"目录不存在：{relative_dir}",code=_J)
	truncated=len(entries)>limit;return ok(context,relative_dir=relative_dir or'.',items=entries[:limit],count=len(entries),truncated=truncated)
def read_file(context:ToolContext,relative_path:str,start_line:int=1,end_line:int|None=None,**_:Any)->dict[str,Any]:
	try:
		path=context.working.resolve(relative_path,must_exist=True)
		if not path.is_file():return fail(context,f"不是文件：{relative_path}",code='not_a_file')
		total_lines=context.working.line_count(relative_path);text=context.working.read_text(relative_path,start_line=start_line,end_line=end_line)
	except PathSecurityError as exc:return fail(context,str(exc),code=_I)
	except FileNotFoundError:return fail(context,f"文件不存在：{relative_path}",code=_J)
	except(ValueError,UnicodeDecodeError)as exc:return fail(context,str(exc),code='read_error')
	truncated=_C
	if len(text)>MAX_READ_CHARS:text=text[:MAX_READ_CHARS];truncated=True
	actual_start=max(1,int(start_line or 1));actual_end=min(int(end_line or total_lines),total_lines);return ok(context,path=relative_path,start_line=actual_start,end_line=actual_end,total_lines=total_lines,content=text,truncated=truncated,language=next((record.language for record in context.bundle.files if record.path==relative_path),'unknown'))
def _display_languages(languages:dict[str,int])->dict[str,int]:
	from repo_pilot.language.registry import display_name;result:dict[str,int]={}
	for(language,count)in languages.items():name=display_name(language);result[name]=result.get(name,0)+count
	return result
TOOLS:list[ToolSpec]=[ToolSpec(name='get_project_summary',description='获取项目语言统计、文件数、目录概览、入口候选与依赖统计。',parameters={_A:_F,_D:{},_E:_C},handler=get_project_summary,permission=_G),ToolSpec(name='list_files',description='列出项目中的文件与目录，可递归；路径相对于工作副本根目录。',parameters={_A:_F,_D:{'relative_dir':{_A:_K,_B:'相对目录，默认为根目录'},'recursive':{_A:'boolean',_B:'是否递归列出'},'limit':{_A:_H,_B:'最多返回条数，默认 200'}},_E:_C},handler=list_files,permission=_G),ToolSpec(name='read_file',description='读取指定文件的文本内容，可限定起止行号；返回行号与总行数。',parameters={_A:_F,_D:{_L:{_A:_K,_B:'文件相对路径'},'start_line':{_A:_H,_B:'起始行，1 开始'},'end_line':{_A:_H,_B:'结束行，含'}},'required':[_L],_E:_C},handler=read_file,permission=_G)]