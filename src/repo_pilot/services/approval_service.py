'审批服务：状态机、hash 校验、Patch 应用与幂等保护。'
from __future__ import annotations
_E='seconds'
_D='json'
_C='applied'
_B='approved'
_A=None
import json
from datetime import datetime,timezone
from pathlib import Path
from repo_pilot.config import Settings,get_settings
from repo_pilot.patching.engine import PatchApplyError,StalePatchError,apply_plan,load_plan,write_plan
from repo_pilot.schemas.repair import ApprovalRecord,PatchApplication,RepairPlan
from repo_pilot.utils.logging import get_logger
from repo_pilot.utils.paths import normalize_rel_path
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_json,write_json_atomic
logger=get_logger('approval')
class ApprovalError(Exception):0
class ApprovalService:
	def __init__(self,settings:Settings|_A=_A,manager:WorkspaceManager|_A=_A)->_A:self.settings=settings or get_settings();self.manager=manager or WorkspaceManager(self.settings)
	def _run_dir(self,project_id:str,run_id:str)->Path:return self.manager.get_run_dir(project_id,run_id)
	def _approval_path(self,project_id:str,run_id:str)->Path:return self._run_dir(project_id,run_id)/'approval.json'
	def _application_path(self,project_id:str,run_id:str)->Path:return self._run_dir(project_id,run_id)/'application.json'
	def get_approval(self,project_id:str,run_id:str)->ApprovalRecord|_A:
		data=read_json(self._approval_path(project_id,run_id))
		if not isinstance(data,dict):return
		try:return ApprovalRecord.model_validate(data)
		except ValueError:return
	def get_application(self,project_id:str,run_id:str)->PatchApplication|_A:
		data=read_json(self._application_path(project_id,run_id))
		if not isinstance(data,dict):return
		try:return PatchApplication.model_validate(data)
		except ValueError:return
	def get_current_plan(self,project_id:str,run_id:str)->RepairPlan|_A:
		path=self._run_dir(project_id,run_id)/'repair_plan.json'
		if not path.exists():return
		try:return load_plan(path)
		except(json.JSONDecodeError,ValueError):return
	def request_approval(self,project_id:str,run_id:str,plan:RepairPlan)->ApprovalRecord:'RepairAgent 产出计划后登记待审批记录（此时尚未修改任何文件）。';now=datetime.now(timezone.utc).isoformat(timespec=_E);target_hashes:dict[str,str]={normalize_rel_path(change.path):change.original_sha256 or''for change in plan.changes};record=ApprovalRecord(run_id=run_id,patch_id=plan.plan_id,patch_hash=plan.patch_hash,status='pending',requested_at=now,target_hashes=target_hashes);self._write_approval(project_id,run_id,record);self._append_history(project_id,run_id,record);logger.info('等待用户审批：run=%s patch=%s',run_id,plan.plan_id);return record
	def record_decision(self,project_id:str,run_id:str,decision:str,comment:str|_A=_A)->ApprovalRecord:
		B='revision_requested';A='rejected';mapping={'approve':_B,_B:_B,'reject':A,A:A,'revise':B,B:B};status=mapping.get((decision or'').strip().lower())
		if status is _A:raise ApprovalError(f"未知审批决定：{decision!r}")
		record=self.get_approval(project_id,run_id)
		if record is _A:raise ApprovalError('该运行没有待审批的 Patch')
		if record.status==_C:raise ApprovalError('该 Patch 已经应用，不能再次改变审批状态')
		record.status=status;record.decided_at=datetime.now(timezone.utc).isoformat(timespec=_E);record.comment=comment;record.apply_error=_A;self._write_approval(project_id,run_id,record);self._append_history(project_id,run_id,record);logger.info('审批决定：run=%s status=%s',run_id,status);return record
	def apply(self,project_id:str,run_id:str)->PatchApplication:
		'唯一允许修改工作副本的入口：必须已 approved，且 hash 全部一致。';approval=self.get_approval(project_id,run_id)
		if approval is _A:raise ApprovalError('缺少审批记录，禁止应用 Patch')
		plan=self.get_current_plan(project_id,run_id)
		if plan is _A:raise ApprovalError('缺少 Patch 计划，禁止应用')
		if plan.plan_id!=approval.patch_id:raise ApprovalError('审批记录与当前 Patch 不一致，请重新审批')
		existing=self.get_application(project_id,run_id)
		if existing and existing.patch_hash==plan.patch_hash:logger.info('Patch 已应用过，跳过重复应用：%s',plan.plan_id);existing.idempotent_skip=True;return existing
		if approval.status==_C:raise ApprovalError('审批状态为已应用，但缺少应用记录，请检查运行目录')
		if approval.status!=_B:raise ApprovalError(f"Patch 尚未批准（当前状态：{approval.status}），禁止修改工作副本")
		working=self.manager.working_access(project_id);run_dir=self._run_dir(project_id,run_id)
		try:application=apply_plan(working,plan,backup_dir=run_dir/'backup')
		except StalePatchError as exc:approval.status='stale';approval.apply_error=str(exc);self._write_approval(project_id,run_id,approval);logger.warning('拒绝应用过期 Patch：%s',exc);raise
		except PatchApplyError as exc:approval.status=_B;approval.apply_error=str(exc);self._write_approval(project_id,run_id,approval);logger.error('Patch 应用失败：%s',exc);raise
		write_json_atomic(self._application_path(project_id,run_id),application.model_dump(mode=_D));approval.status=_C;approval.apply_error=_A;self._write_approval(project_id,run_id,approval);plan.applied=True;write_plan(run_dir,plan)
		try:from repo_pilot.indexing.index_builder import build_index;build_index(project_id,self.settings)
		except Exception as exc:logger.warning('应用后重建索引失败：%s',exc)
		return application
	def _write_approval(self,project_id:str,run_id:str,record:ApprovalRecord)->_A:write_json_atomic(self._approval_path(project_id,run_id),record.model_dump(mode=_D))
	def _append_history(self,project_id:str,run_id:str,record:ApprovalRecord)->_A:
		path=self._run_dir(project_id,run_id)/'approvals.jsonl'
		with path.open('a',encoding='utf-8')as handle:handle.write(json.dumps(record.model_dump(mode=_D),ensure_ascii=False)+'\n')