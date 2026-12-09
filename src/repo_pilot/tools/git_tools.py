'Git / 工作副本差异工具。\n\n第一版导入时会剥离 .git，因此“Git 状态”以 source/ 基线为准；\n若用户手动保留了 .git，仍以基线差异为准，避免执行任意 git 命令。\n'
from __future__ import annotations
_J='string'
_I='description'
_H='object'
_G='additionalProperties'
_F='properties'
_E='replace'
_D=False
_C='working'
_B='type'
_A=None
import difflib
from pathlib import Path
from typing import Any
from repo_pilot.tools.registry import ToolContext,ToolSpec,fail,ok
from repo_pilot.utils.paths import PathSecurityError,safe_join,to_posix
MAX_DIFF_CHARS=20000
def get_git_status(context:ToolContext,**_:Any)->dict[str,Any]:
	try:changed=context.manager.changed_files(context.project_id)
	except Exception as exc:return fail(context,f"读取工作副本状态失败：{exc}",code='workspace_error')
	items:list[dict[str,str]]=[]
	for rel in changed:
		try:source_path=safe_join(context.source.root,rel);working_path=safe_join(context.working.root,rel)
		except PathSecurityError:continue
		if not source_path.exists()and working_path.exists():status='added'
		elif source_path.exists()and not working_path.exists():status='deleted'
		else:status='modified'
		items.append({'path':rel,'status':status})
	return ok(context,items=items,count=len(items),baseline='source/',clean=not items,note='工作副本与 source/ 原始基线对比；不执行任意 git 命令。')
def get_diff(context:ToolContext,path:str|_A=_A,scope:str=_C,**_:Any)->dict[str,Any]:
	C='source-baseline';B='patch.diff';A='\n';scope=(scope or _C).lower()
	if scope=='patch':
		if context.run_dir is _A:return fail(context,'当前上下文没有运行目录，无法读取 Patch',code='no_run')
		patch_path=Path(context.run_dir)/B
		if not patch_path.exists():return fail(context,'本次运行尚未生成 Patch',code='not_found')
		diff=patch_path.read_text(encoding='utf-8',errors=_E);return _diff_result(context,diff,source=B,path=_A)
	try:
		if path:
			rel=to_posix(safe_join(context.working.root,path),context.working.root);source_file=safe_join(context.source.root,rel);working_file=safe_join(context.working.root,rel);old_lines=_read_lines(source_file);new_lines=_read_lines(working_file);diff=''.join(line if line.endswith(A)else line+A for line in difflib.unified_diff(old_lines,new_lines,fromfile=f"a/{rel}",tofile=f"b/{rel}",lineterm=A))
			if not diff:return ok(context,diff='',path=rel,changed=_D)
			return _diff_result(context,diff,source=C,path=rel)
		diff=context.manager.working_diff(context.project_id);return _diff_result(context,diff,source=C,path=_A)
	except PathSecurityError as exc:return fail(context,str(exc),code='path_denied')
	except OSError as exc:return fail(context,f"读取差异失败：{exc}",code='read_error')
def _diff_result(context:ToolContext,diff:str,*,source:str,path:str|_A)->dict[str,Any]:truncated=len(diff)>MAX_DIFF_CHARS;return ok(context,diff=diff[:MAX_DIFF_CHARS],truncated=truncated,changed=bool(diff.strip()),diff_source=source,path=path)
def _read_lines(path:Path)->list[str]:
	if not path.exists():return[]
	try:return path.read_text(encoding='utf-8',errors=_E).splitlines()
	except OSError:return[]
TOOLS:list[ToolSpec]=[ToolSpec(name='get_git_status',description='查看工作副本相对 source/ 原始基线的文件变更状态。',parameters={_B:_H,_F:{},_G:_D},handler=get_git_status,permission='read'),ToolSpec(name='get_diff',description='查看工作副本相对基线的 Diff，或本次运行生成的 Patch Diff。',parameters={_B:_H,_F:{'path':{_B:_J,_I:'只看某个文件的差异'},'scope':{_B:_J,'enum':[_C,'patch'],_I:'working=工作副本对比基线；patch=本次运行 Patch'}},_G:_D},handler=get_diff,permission='read')]