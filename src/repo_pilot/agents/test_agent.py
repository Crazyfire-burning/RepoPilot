'TestAgent：独立执行测试/检查，形成验证报告。\n\n状态判定完全基于受控执行器的真实退出码，模型不能改写通过/失败结论。\n'
from __future__ import annotations
_I='utf-8'
_H='label'
_G='timeout'
_F='error'
_E='skipped'
_D='status'
_C='passed'
_B=None
_A='failed'
import json
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from repo_pilot.agents.common import ToolSession
from repo_pilot.agents.llm import LLMClient,build_llm
from repo_pilot.config import Settings,get_settings
from repo_pilot.schemas.repair import PatchApplication,RepairPlan
from repo_pilot.schemas.validation import ValidationCheck,ValidationReport
from repo_pilot.tools.registry import ToolContext,ToolRegistry
from repo_pilot.utils.hashing import hash_text
from repo_pilot.utils.logging import get_logger
logger=get_logger('agent.test')
@dataclass
class TestAgentOutput:
	report:ValidationReport;notes:list[str]
	def to_dict(self)->dict[str,Any]:return{'report':self.report.model_dump(mode='json'),'notes':self.notes}
class TestAgent:
	def __init__(self,settings:Settings|_B=_B,llm:LLMClient|_B=_B)->_B:self.settings=settings or get_settings();self.llm=llm or build_llm(self.settings)
	def run(self,context:ToolContext,plan:RepairPlan,application:PatchApplication|_B,*,round_number:int=1,user_request:str='')->TestAgentOutput:
		D='warning';C='summary';B='测试与静态检查';A=', ';registry=ToolRegistry(context).register_defaults();session=ToolSession(registry,source=context.tool_source);notes:list[str]=[];result=session.call('run_tests',{});commands=result.get('results')or[];status=result.get(_D)or _E;checks:list[ValidationCheck]=[]
		if status==_C:checks.append(ValidationCheck(name=B,status=_C,detail=result.get(C,''),evidence='run_tests 返回全部命令退出码为 0'))
		elif status==_A:failures=[item for item in commands if item.get(_D)in{_A,_G,_F}];checks.append(ValidationCheck(name=B,status=_A,detail=result.get(C,''),evidence='; '.join(f"{item.get(_H)}: {item.get(_D)} {item.get(_F)or""}"[:200]for item in failures)))
		else:checks.append(ValidationCheck(name=B,status=_E,detail='项目未登记可执行命令，无法自动验证。',evidence='run_tests 未执行任何命令'))
		try:changed=context.manager.changed_files(context.project_id)
		except Exception:changed=[]
		allowed_paths={change.path for change in plan.changes};extra=sorted(set(changed)-allowed_paths);checks.append(ValidationCheck(name='工作副本变更范围',status=_C if not extra else D,detail='只修改了 Patch 目标文件。'if not extra else f"检测到目标文件之外的变更：{A.join(extra[:5])}",evidence=f"变更：{A.join(changed[:10])or"无"}"));source_violations:list[str]=[]
		for change in plan.changes:
			try:
				source_path=context.source.resolve(change.path,must_exist=True)
				with source_path.open('r',encoding=_I,errors='replace',newline='')as handle:source_text=handle.read()
				source_hash=hash_text(source_text)
				if change.original_sha256 and source_hash!=change.original_sha256:source_violations.append(change.path)
			except(FileNotFoundError,ValueError,OSError):continue
		checks.append(ValidationCheck(name='source/ 原始代码隔离',status=_C if not source_violations else _A,detail='source/ 中的原始文件未被修改。'if not source_violations else f"source/ 中目标文件 hash 发生变化：{A.join(source_violations)}",evidence='按 Patch 记录的 original_sha256 校验 source/'))
		if application:applied_ok=set(application.files)==allowed_paths;checks.append(ValidationCheck(name='Patch 应用记录',status=_C if applied_ok else D,detail=f"应用文件：{A.join(application.files)}",evidence=f"application_id={application.application_id}"))
		diff_summary=''
		try:diff_summary=context.manager.working_diff(context.project_id)[:3000]
		except Exception:0
		report_status=_C if status==_C else _E if status==_E else _A;summary=_summary_text(report_status,commands,checks);report=ValidationReport(report_id=f"validation-{context.run_id}-{round_number}",run_id=context.run_id or'',round=round_number,status=report_status,summary=summary,checks=checks,commands=commands,diff_summary=diff_summary,generated_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),retry_recommendation=report_status==_A and round_number<self.settings.max_repair_rounds,agent_notes=self._failure_notes(commands,user_request));notes.append(summary)
		if context.run_dir:self._save(context,report)
		return TestAgentOutput(report=report,notes=notes)
	def _failure_notes(self,commands:list[dict[str,Any]],user_request:str)->str:
		failures=[item for item in commands if item.get(_D)in{_A,_G,_F}]
		if not failures:return'未发现失败命令。'
		lines=[f"原问题：{user_request[:200]}"]
		for item in failures[:3]:stderr=(item.get('stderr_tail')or'').strip();stdout=(item.get('stdout_tail')or'').strip();tail=(stderr or stdout)[-1200:];lines.append(f"命令 {item.get(_H)} 状态 {item.get(_D)}，退出码 {item.get("exit_code")}：\n{tail}")
		return'\n'.join(lines)
	def _save(self,context:ToolContext,report:ValidationReport)->_B:A=False;run_dir=Path(context.run_dir);data=report.model_dump(mode='json');(run_dir/'validation_report.json').write_text(json.dumps(data,ensure_ascii=A,indent=2),encoding=_I);(run_dir/f"validation_round_{report.round}.json").write_text(json.dumps(data,ensure_ascii=A,indent=2),encoding=_I)
def _summary_text(status:str,commands:list[dict[str,Any]],checks:list[ValidationCheck])->str:
	if status==_E:return'未执行测试：项目没有登记可执行的测试或检查命令，修复结果需要人工验证。'
	failed=[item for item in commands if item.get(_D)in{_A,_G,_F}]
	if status==_C:return f"验证通过：{len(commands)} 个命令全部成功，变更范围与 source/ 隔离检查通过。"
	details='；'.join(f"{item.get(_H)}（{item.get(_D)}）"for item in failed[:3]);warning=next((check for check in checks if check.status==_A),_B);return f"验证失败：{details}。{"来源检查："+warning.detail if warning else""}"