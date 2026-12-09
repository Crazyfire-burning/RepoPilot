'报告服务：Run 记录、最终报告与历史查询。'
from __future__ import annotations
_W='awaiting_approval'
_V='validation_failed'
_U='applied_unverified'
_T='verified'
_S='understood'
_R='final_report.json'
_Q='evidence'
_P='application.json'
_O='application'
_N='approval.json'
_M='project_name'
_L='created_at'
_K='bug_fix'
_J='final_report.md'
_I='project_id'
_H='json'
_G='task.json'
_F='failed'
_E='rejected'
_D='status'
_C='utf-8'
_B='understand'
_A=None
import json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from repo_pilot.config import Settings,get_settings
from repo_pilot.schemas.project import RunRecord
from repo_pilot.schemas.report import FinalReport
from repo_pilot.utils.logging import get_logger
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import now_iso,read_json,write_json_atomic
logger=get_logger('report')
LIMITATIONS=['第一版为语法级索引，不承诺完整调用图、精确类型推导与数据流分析。','外部依赖无法解析时标记为 external/unresolved，不代表代码错误。','自动修复仅覆盖规则库（或 LLM 配置）中可识别的少量模式，其他问题需人工处理。','测试执行受项目已登记命令与环境限制；未登记命令时报告会标记为未验证。']
class ReportService:
	def __init__(self,settings:Settings|_A=_A,manager:WorkspaceManager|_A=_A)->_A:self.settings=settings or get_settings();self.manager=manager or WorkspaceManager(self.settings)
	def run_dir(self,project_id:str,run_id:str)->Path:return self.manager.get_run_dir(project_id,run_id)
	def task_path(self,project_id:str,run_id:str)->Path:return self.run_dir(project_id,run_id)/_G
	def create_task(self,*,project_id:str,run_id:str,request:str,task_type:str,mode:str,max_repair_rounds:int)->RunRecord:timestamp=now_iso();record=RunRecord(run_id=run_id,project_id=project_id,user_request=request,task_type=task_type if task_type in{_B,_K}else _B,status='created',created_at=timestamp,updated_at=timestamp,mode=mode,max_repair_rounds=max_repair_rounds);write_json_atomic(self.task_path(project_id,run_id),record.model_dump(mode=_H));return record
	def read_task(self,project_id:str,run_id:str)->RunRecord|_A:
		data=read_json(self.task_path(project_id,run_id))
		if not isinstance(data,dict):return
		try:return RunRecord.model_validate(data)
		except ValueError:return
	def write_task(self,task:RunRecord)->_A:task.updated_at=now_iso();write_json_atomic(self.task_path(task.project_id,task.run_id),task.model_dump(mode=_H))
	def update_task(self,project_id:str,run_id:str,**fields:Any)->RunRecord|_A:
		task=self.read_task(project_id,run_id)
		if task is _A:return
		for(key,value)in fields.items():
			if hasattr(task,key):setattr(task,key,value)
		self.write_task(task);return task
	def list_runs(self,project_id:str)->list[dict[str,Any]]:
		runs_dir=self.manager.get_runs_dir(project_id);runs:list[dict[str,Any]]=[]
		if not runs_dir.exists():return runs
		for entry in runs_dir.iterdir():
			if not entry.is_dir():continue
			task=read_json(entry/_G)
			if isinstance(task,dict):runs.append(task)
		runs.sort(key=lambda item:item.get(_L,''),reverse=True);return runs
	def list_all_runs(self)->list[dict[str,Any]]:
		results:list[dict[str,Any]]=[]
		for project in self.manager.list_projects():
			for run in self.list_runs(project[_I]):run=dict(run);run[_M]=project.get('name',project[_I]);results.append(run)
		results.sort(key=lambda item:item.get(_L,''),reverse=True);return results
	def save_json(self,project_id:str,run_id:str,filename:str,data:Any)->Path:path=self.run_dir(project_id,run_id)/filename;write_json_atomic(path,data);return path
	def load_json(self,project_id:str,run_id:str,filename:str,default:Any=_A)->Any:return read_json(self.run_dir(project_id,run_id)/filename,default)
	def finalize(self,*,state:dict[str,Any],outcome:str,summary:str)->FinalReport:project_id=state.get(_I,'');run_id=state.get('run_id','');task_type=state.get('task_type',_B);validation_reports=state.get('validation_reports')or[];validation=validation_reports[-1]if validation_reports else _A;approval=self.load_json(project_id,run_id,_N);application=state.get(_O)or self.load_json(project_id,run_id,_P);report=FinalReport(run_id=run_id,project_id=project_id,project_name=state.get(_M,''),task_type=task_type if task_type in{_B,_K}else _B,outcome=outcome,status=_outcome_status(outcome),request=state.get('user_request',''),summary=summary,answer=state.get('answer',''),issue=state.get('issue'),repair_plan=state.get('repair_plan'),approval=approval,application=application,validation=validation,evidence=state.get(_Q)or[],entrypoints=(state.get('project_summary')or{}).get('entrypoints')or[],tool_trace=state.get('tool_trace')or[],notes=state.get('notes')or[],limitations=LIMITATIONS,mode=state.get('mode','offline'),generated_at=datetime.now(timezone.utc).isoformat(timespec='seconds'));data=report.model_dump(mode=_H);write_json_atomic(self.run_dir(project_id,run_id)/_R,data);markdown=render_markdown(report);(self.run_dir(project_id,run_id)/_J).write_text(markdown,encoding=_C);self.update_task(project_id,run_id,status=report.status,final_report_path=_J,approval_status=(approval or{}).get(_D,state.get('approval_status')),patch_id=state.get('patch_id'),repair_round=state.get('retry_count',0));return report
	def get_run_detail(self,project_id:str,run_id:str)->dict[str,Any]:A='replace';run_dir=self.run_dir(project_id,run_id);detail:dict[str,Any]={'task':self.load_json(project_id,run_id,_G),'approval':self.load_json(project_id,run_id,_N),'plan':self.load_json(project_id,run_id,'repair_plan.json'),_O:self.load_json(project_id,run_id,_P),'validation':self.load_json(project_id,run_id,'validation_report.json'),'final_report':self.load_json(project_id,run_id,_R),'issues':self.load_json(project_id,run_id,'issues.json',[]),_Q:self.load_json(project_id,run_id,'evidence.json',[]),'events':_read_events(run_dir/'events.jsonl'),'review_result':self.load_json(project_id,run_id,'review_result.json'),'run_dir':str(run_dir)};patch_path=run_dir/'patch.diff';detail['patch_diff']=patch_path.read_text(encoding=_C,errors=A)if patch_path.exists()else'';report_path=run_dir/_J;detail['report_markdown']=report_path.read_text(encoding=_C,errors=A)if report_path.exists()else'';return detail
def _outcome_status(outcome:str)->str:A='completed';return{_S:A,_T:'validated',_U:A,_E:_E,_V:_F,_F:_F,'review_rejected':_F,'review_failed':_F,_W:'running'}.get(outcome,A)
def _read_events(path:Path)->list[dict[str,Any]]:
	if not path.exists():return[]
	events=[]
	for line in path.read_text(encoding=_C).splitlines():
		if not line.strip():continue
		try:events.append(json.loads(line))
		except json.JSONDecodeError:continue
	return events
def render_markdown(report:FinalReport)->str:
	F='start_line';E='agent_notes';D='apply_error';C='comment';B='path';A='root_cause_hypothesis';lines:list[str]=[];title='项目理解报告'if report.task_type==_B else'Bug 修复报告';lines.append(f"# RepoPilot {title}");lines.append('');lines.append(f"- 项目：**{report.project_name or report.project_id}**（`{report.project_id}`）");lines.append(f"- 运行：`{report.run_id}`");lines.append(f"- 任务：{report.request}");lines.append(f"- 状态：**{_outcome_label(report.outcome)}**（{report.status}）");lines.append(f"- 模式：{"LLM"if report.mode=="llm"else"离线确定性"}");lines.append(f"- 生成时间：{report.generated_at}");lines.append('');lines.append('## 结论摘要');lines.append(report.summary or'（无摘要）');lines.append('')
	if report.task_type==_B:lines.append('## 项目理解正文');lines.append(report.answer or'（无正文）');lines.append('')
	else:
		if report.issue:
			issue=report.issue;lines.append('## 1. 问题诊断');lines.append(f"- 标题：{issue.get("title","")}");lines.append(f"- 严重程度：{issue.get("severity","")}；置信度：{issue.get("confidence","")}");lines.append(f"- 相关文件：{", ".join(f"`{item}`"for item in issue.get("related_files")or[])or"无"}")
			if issue.get(A):lines.append(f"- 根因假设：{issue[A]}")
			lines.append('')
		if report.repair_plan:
			plan=report.repair_plan;lines.append('## 2. 修复方案');lines.append(f"- 根因分析：{plan.get("root_cause","")}");lines.append(f"- 方案：{plan.get("approach","")}");lines.append(f"- Patch hash：`{plan.get("patch_hash","")}`（版本 {plan.get("version",1)}）");lines.append('');lines.append('### 修改文件');lines.append('| 文件 | 原 hash | 新 hash | + | - |');lines.append('|---|---|---|---:|---:|')
			for change in plan.get('changes')or[]:lines.append(f"| `{change.get(B)}` | `{str(change.get("original_sha256"))[:12]}` | `{str(change.get("new_sha256"))[:12]}` | {change.get("additions",0)} | {change.get("deletions",0)} |")
			lines.append('');lines.append('### 风险与测试计划')
			for risk in plan.get('risks')or[]:lines.append(f"- 风险：{risk}")
			for item in plan.get('test_plan')or[]:lines.append(f"- 验证：{item}")
			lines.append('')
			if report.approval:
				lines.append('## 3. 用户审批');lines.append(f"- 状态：**{_approval_label(report.approval.get(_D))}**");lines.append(f"- 决定时间：{report.approval.get("decided_at")or"未决定"}")
				if report.approval.get(C):lines.append(f"- 意见：{report.approval[C]}")
				if report.approval.get(D):lines.append(f"- 应用错误：{report.approval[D]}")
				lines.append('')
		if report.application:lines.append('## 4. Patch 应用');lines.append(f"- 应用 ID：`{report.application.get("application_id")}`");lines.append(f"- 应用时间：{report.application.get("applied_at")}");lines.append(f"- 文件：{", ".join(f"`{item}`"for item in report.application.get("files")or[])}");lines.append('- 备份目录：`backup/`（应用前文件快照）');lines.append('')
		if report.validation:
			validation=report.validation;lines.append('## 5. 测试验证');lines.append(f"- 结果：**{validation.get(_D)}**");lines.append(f"- 摘要：{validation.get("summary","")}")
			for check in validation.get('checks')or[]:lines.append(f"- {check.get("name")}：{check.get(_D)} — {check.get("detail","")}")
			if validation.get(E):lines.append('');lines.append('```text');lines.append(str(validation[E])[:4000]);lines.append('```')
			lines.append('')
	if report.evidence:
		lines.append('## 证据列表');lines.append('| ID | 类型 | 位置 | 说明 |');lines.append('|---|---|---|---|')
		for item in report.evidence[:30]:location=item.get(B,'')+(f":{item.get(F)}"if item.get(F)else'');description=(item.get('description')or'').replace('|','\\|')[:80];lines.append(f"| {item.get("evidence_id")} | {item.get("kind")} | `{location}` | {description} |")
		lines.append('')
	if report.notes:lines.append('## 执行备注');lines.extend(f"- {note}"for note in report.notes);lines.append('')
	lines.append('## 已知边界');lines.extend(f"- {item}"for item in report.limitations);lines.append('');return'\n'.join(lines)
def _outcome_label(outcome:str)->str:return{_S:'项目理解完成',_T:'修复已验证通过',_U:'Patch 已应用但未验证',_E:'用户拒绝 Patch',_V:'验证失败',_F:'运行失败',_W:'等待审批'}.get(outcome,outcome)
def _approval_label(status:str|_A)->str:return{'pending':'待审批','approved':'已批准',_E:'已拒绝','revision_requested':'要求修改','applied':'已应用','stale':'已过期'}.get(status or'',status or'—')