'Patch 相关工具：生成 Patch、应用已审批 Patch、回滚工作副本。'
from __future__ import annotations
_S='write_working'
_R='approach'
_Q='root_cause'
_P='changes'
_O='required'
_N='explanation'
_M='no_run'
_L=False
_K='array'
_J='items'
_I='additionalProperties'
_H='new_content'
_G='path'
_F='description'
_E='object'
_D='properties'
_C='string'
_B=None
_A='type'
import json
from pathlib import Path
from typing import Any
from repo_pilot.patching.engine import FileEdit,PatchError,build_plan,load_plan,write_plan
from repo_pilot.tools.registry import ToolContext,ToolSpec,fail,ok
def create_patch(context:ToolContext,changes:list[dict[str,Any]],root_cause:str,approach:str,risks:list[str]|_B=_B,test_plan:list[str]|_B=_B,rationale:str='',rule_id:str|_B=_B,confidence:float|_B=_B,**_:Any)->dict[str,Any]:
	'生成 Patch 文件；不会修改 working/。';A='repair_plan.json'
	if context.run_dir is _B or context.run_id is _B:return fail(context,'缺少运行上下文，无法生成 Patch',code=_M)
	if not isinstance(changes,list)or not changes:return fail(context,'changes 不能为空，需要 [{path, new_content}] 列表')
	edits:list[FileEdit]=[]
	for item in changes:
		if not isinstance(item,dict):return fail(context,'changes 元素必须是对象')
		path=str(item.get(_G)or'').strip();new_content=item.get(_H)
		if not path or not isinstance(new_content,str):return fail(context,'每个 change 需要 path 与字符串类型的 new_content')
		edits.append(FileEdit(path=path,new_content=new_content,explanation=str(item.get(_N)or'')))
	version=1;existing_path=Path(context.run_dir)/A
	if existing_path.exists():
		try:version=load_plan(existing_path).version+1
		except(json.JSONDecodeError,ValueError):version=1
	try:plan=build_plan(context.working,run_id=context.run_id,issue_id=str(context.extra.get('issue_id')or'issue'),edits=edits,root_cause=root_cause,approach=approach,risks=risks,test_plan=test_plan,rationale=rationale,rule_id=rule_id,version=version,confidence=float(confidence if confidence is not _B else .6))
	except PatchError as exc:return fail(context,str(exc),code='patch_error')
	write_plan(Path(context.run_dir),plan);return ok(context,plan_id=plan.plan_id,version=plan.version,patch_hash=plan.patch_hash,diff=plan.diff,changes=[change.model_dump(mode='json')for change in plan.changes],risks=plan.risks,test_plan=plan.test_plan,path=A,note='Patch 已生成并保存，但尚未应用；必须经用户审批。')
def apply_approved_patch(context:ToolContext,**_:Any)->dict[str,Any]:
	if context.run_id is _B or context.approval_service is _B:return fail(context,'缺少审批上下文，无法应用 Patch',code=_M)
	try:application=context.approval_service.apply(context.project_id,context.run_id)
	except Exception as exc:return fail(context,str(exc),code='apply_rejected')
	return ok(context,application=application.model_dump(mode='json'),applied_files=application.files,note='Patch 已应用到 working/，source/ 未修改。')
def rollback_working_copy(context:ToolContext,**_:Any)->dict[str,Any]:
	'将工作副本恢复到 source/ 基线（受控写入）。'
	try:
		changed_before=context.manager.changed_files(context.project_id);context.manager.reset_working_copy(context.project_id)
		try:from repo_pilot.indexing.index_builder import build_index;build_index(context.project_id,context.settings)
		except Exception:0
	except Exception as exc:return fail(context,f"回滚失败：{exc}",code='rollback_error')
	return ok(context,restored_from='source/',reverted_files=changed_before,note='工作副本已重置为 source/ 基线。')
TOOLS:list[ToolSpec]=[ToolSpec(name='create_patch',description='根据完整的新文件内容生成 unified diff Patch 并保存，不修改工作副本。',parameters={_A:_E,_D:{_P:{_A:_K,_F:'文件修改列表',_J:{_A:_E,_D:{_G:{_A:_C},_H:{_A:_C,_F:'修改后的完整文件内容'},_N:{_A:_C}},_O:[_G,_H]}},_Q:{_A:_C,_F:'根因分析'},_R:{_A:_C,_F:'修复方案'},'risks':{_A:_K,_J:{_A:_C}},'test_plan':{_A:_K,_J:{_A:_C}},'rationale':{_A:_C},'rule_id':{_A:_C},'confidence':{_A:'number'}},_O:[_P,_Q,_R],_I:_L},handler=create_patch,permission='write_run'),ToolSpec(name='apply_approved_patch',description='应用已由用户批准的 Patch；会再次校验 Patch hash 与目标文件 hash。',parameters={_A:_E,_D:{},_I:_L},handler=apply_approved_patch,permission=_S),ToolSpec(name='rollback_working_copy',description='将工作副本回滚到 source/ 原始基线，用于撤销本次修复。',parameters={_A:_E,_D:{},_I:_L},handler=rollback_working_copy,permission=_S)]