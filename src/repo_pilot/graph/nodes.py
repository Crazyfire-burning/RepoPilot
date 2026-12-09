'LangGraph 节点实现。'
from __future__ import annotations
_d='patch_hash'
_c='patch_id'
_b='tool_trace'
_a='answer'
_Z='code_agent_done'
_Y='project_name'
_X='max_repair_rounds'
_W='summary'
_V='repair_plan'
_U='validation_failure'
_T='mode'
_S='bug_fix'
_R='evidence'
_Q='revision_count'
_P='understand'
_O='task_type'
_N='application'
_M='validation_reports'
_L='attempted_rules'
_K='running'
_J='user_request'
_I='approval_status'
_H='retry_count'
_G='failed'
_F='json'
_E='notes'
_D='run_id'
_C='project_id'
_B=None
_A='error'
from typing import Any
from langgraph.types import interrupt
from repo_pilot.agents.code_agent import CodeAgent
from repo_pilot.agents.llm import build_llm
from repo_pilot.agents.repair_agent import RepairAgent
from repo_pilot.agents.supervisor import Supervisor
from repo_pilot.agents.test_agent import TestAgent
from repo_pilot.config import Settings,get_settings
from repo_pilot.graph.state import RepoPilotState
from repo_pilot.indexing.index_builder import build_index,build_project_summary,load_index
from repo_pilot.patching.engine import PatchApplyError,StalePatchError
from repo_pilot.schemas.issue import CodeIssue,Evidence
from repo_pilot.schemas.repair import PatchApplication,RepairPlan
from repo_pilot.services.approval_service import ApprovalError,ApprovalService
from repo_pilot.services.report_service import ReportService
from repo_pilot.services.runtime_diagnostic import RuntimeDiagnosticService
from repo_pilot.tools.registry import ToolContext
from repo_pilot.utils.logging import EventLogger,get_logger,jsonable
from repo_pilot.workspace.manager import WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata
logger=get_logger('graph')
class WorkflowNodes:
	def __init__(self,settings:Settings|_B=_B)->_B:self.settings=settings or get_settings();self.manager=WorkspaceManager(self.settings);self.report_service=ReportService(self.settings,self.manager);self.approval_service=ApprovalService(self.settings,self.manager);self.supervisor=Supervisor();llm=build_llm(self.settings);self._code_agent=CodeAgent(self.settings,llm);self._repair_agent=RepairAgent(self.settings,llm);self._test_agent=TestAgent(self.settings,llm)
	def _context(self,state:RepoPilotState,*,tool_source:str|_B=_B)->ToolContext:project_id=state[_C];run_id=state.get(_D)or'';bundle=load_index(project_id,self.settings);run_dir=self.manager.get_run_dir(project_id,run_id)if run_id else _B;return ToolContext(project_id=project_id,project_root=self.manager.get_project_root(project_id),working=self.manager.working_access(project_id),source=self.manager.source_access(project_id),bundle=bundle,settings=self.settings,manager=self.manager,run_id=run_id,run_dir=run_dir,event_logger=EventLogger(run_dir)if run_dir else _B,approval_service=self.approval_service,user_request=state.get(_J,''),tool_source=tool_source or'local')
	def _run_code_agent(self,state:RepoPilotState,task_type:str):
		'执行 CodeAgent；启用 MCP 时使用 MCP Server 提供的只读工具。';use_mcp=bool(state.get('use_mcp'));context=self._context(state,tool_source='mcp'if use_mcp else'local');client=_B
		try:
			if use_mcp:
				from repo_pilot.mcp.client import MCPClient,build_mcp_registry;client=MCPClient(self.settings).start();registry=build_mcp_registry(context,client,run_dir=context.run_dir);output=self._code_agent.run(context,state.get(_J,''),task_type,registry=registry);note='本次 CodeAgent 通过 MCP Server 工具获取代码证据（工具来源：mcp）。'
				if note not in output.notes:output.notes.append(note)
				return output
			return self._code_agent.run(context,state.get(_J,''),task_type)
		finally:
			if client is not _B:client.close()
	def _event(self,state:RepoPilotState,event_type:str,message:str,**payload:Any)->_B:
		run_id=state.get(_D)
		if not run_id:return
		try:run_dir=self.manager.get_run_dir(state[_C],run_id);EventLogger(run_dir).log(event_type,message,**payload)
		except Exception:0
	def _merged_notes(self,state:RepoPilotState,extra:list[str])->list[str]:
		notes=list(state.get(_E)or[])
		for item in extra:
			if item and item not in notes:notes.append(item)
		return notes
	def classify_request(self,state:RepoPilotState)->dict[str,Any]:
		A='auto';request=state.get(_J,'');preferred=state.get(_O)or A
		if preferred not in{_P,_S}:preferred=A
		task_type=self.supervisor.classify(request,preferred);plan=self.supervisor.build_plan(task_type,request);runtime={}
		if task_type==_S:
			try:runtime=RuntimeDiagnosticService(self.settings,self.manager).diagnose(state[_C],user_log=request)
			except Exception as exc:self._event(state,'runtime_diagnostic_failed',str(exc))
		self._event(state,'supervisor_classify',f"任务类型：{task_type}",plan=plan);self.report_service.update_task(state[_C],state[_D],task_type=task_type,plan=plan,status=_K);notes=self._merged_notes(state,[f"Supervisor 将任务分类为 {"Bug 修复"if task_type==_S else"项目理解"}。",'运行模式：'+('LLM'if self.settings.llm_enabled else'离线确定性')+'。']);return{_O:task_type,'plan':plan,_T:self.settings.effective_mode,_X:self.settings.max_repair_rounds,'max_revisions':5,'max_review_rounds':2,'runtime_diagnostics':runtime,'review_count':int(state.get('review_count')or 0),'review_result':state.get('review_result'),'review_feedback':state.get('review_feedback'),_E:notes,_H:int(state.get(_H)or 0),_Q:int(state.get(_Q)or 0),_L:list(state.get(_L)or[]),_M:list(state.get(_M)or[])}
	def load_project_manifest(self,state:RepoPilotState)->dict[str,Any]:
		project_id=state[_C]
		try:
			project_root=self.manager.get_project_root(project_id);metadata=read_project_metadata(project_root)
			if not(project_root/'index'/'manifest.json').exists():build_index(project_id,self.settings)
			bundle=load_index(project_id,self.settings);summary=build_project_summary(project_id,bundle,metadata)
		except Exception as exc:self._event(state,_A,f"加载项目失败：{exc}");return{_A:f"加载项目清单失败：{exc}"}
		self._event(state,'load_manifest',f"项目 {metadata.name} 已加载",files=summary.file_count,symbols=len(bundle.symbols));return{_Y:metadata.name,'project_summary':summary.model_dump(mode=_F),_X:self.settings.max_repair_rounds,_E:self._merged_notes(state,[f"项目清单已加载：{summary.file_count} 个文件，{len(bundle.symbols)} 个符号。"])}
	def code_agent_understand(self,state:RepoPilotState)->dict[str,Any]:
		try:output=self._run_code_agent(state,_P);self.report_service.save_json(state[_C],state[_D],'understanding_report.json',output.to_dict());self._event(state,_Z,'CodeAgent 完成项目理解',evidence=len(output.evidence),tools=len(output.tool_trace));return{_a:output.answer,_R:[item.model_dump(mode=_F)for item in output.evidence],_b:output.tool_trace,_T:output.mode,_E:self._merged_notes(state,output.notes),_A:_B}
		except Exception as exc:logger.exception('CodeAgent 项目理解失败');return{_A:f"CodeAgent 项目理解失败：{type(exc).__name__}: {exc}"}
	def code_agent_bug(self,state:RepoPilotState)->dict[str,Any]:
		try:
			output=self._run_code_agent(state,_S);issue=output.issue
			if issue is _B:return{_A:'CodeAgent 未能生成问题诊断。'}
			self.report_service.save_json(state[_C],state[_D],'issues.json',[issue.model_dump(mode=_F)]);self.report_service.save_json(state[_C],state[_D],'evidence.json',[item.model_dump(mode=_F)for item in output.evidence]);self._event(state,_Z,'CodeAgent 完成 Bug 诊断',evidence=len(output.evidence),tools=len(output.tool_trace),files=len(issue.related_files));return{_a:output.answer,'issue':issue.model_dump(mode=_F),'issues':[issue.model_dump(mode=_F)],_R:[item.model_dump(mode=_F)for item in output.evidence],_b:output.tool_trace,_T:output.mode,_E:self._merged_notes(state,output.notes),_A:_B}
		except Exception as exc:logger.exception('CodeAgent Bug 诊断失败');return{_A:f"CodeAgent Bug 诊断失败：{type(exc).__name__}: {exc}"}
	def repair_agent(self,state:RepoPilotState)->dict[str,Any]:
		A='patch.diff'
		try:
			context=self._context(state);issue_data=state.get('issue')
			if not issue_data:return{_A:'缺少 CodeIssue，无法进入修复阶段。'}
			issue=CodeIssue.model_validate(issue_data);evidence=[Evidence.model_validate(item)for item in state.get(_R)or[]];output=self._repair_agent.run(context,issue,evidence,previous_failure=state.get(_U)or state.get('review_feedback'),attempted_rules=state.get(_L)or[]);notes=self._merged_notes(state,output.notes)
			if output.plan is _B:self._event(state,'repair_failed',output.error or'未能生成修复方案');return{_A:output.error or'RepairAgent 未能生成修复方案。',_E:notes}
			plan=output.plan;self.report_service.update_task(state[_C],state[_D],status=_K,patch_id=plan.plan_id,patch_path=A,repair_round=int(state.get(_H)or 0));self._event(state,'repair_plan_ready',f"修复方案已生成：{plan.plan_id}",version=plan.version,rule=plan.rule_id,files=[change.path for change in plan.changes]);attempted=list(state.get(_L)or[])
			if plan.rule_id and plan.rule_id not in attempted:attempted.append(plan.rule_id)
			return{_V:plan.model_dump(mode=_F),_c:plan.plan_id,'patch_path':A,_d:plan.patch_hash,_L:attempted,_E:notes,_A:_B,_U:_B}
		except Exception as exc:logger.exception('RepairAgent 失败');return{_A:f"RepairAgent 失败：{type(exc).__name__}: {exc}"}
	def review_patch(self,state:RepoPilotState)->dict[str,Any]:
		plan_data=state.get(_V)
		if not plan_data:return{_A:'缺少 Patch 计划，无法审查。'}
		try:
			plan=RepairPlan.model_validate(plan_data);issue=CodeIssue.model_validate(state['issue'])if state.get('issue')else _B;evidence=[Evidence.model_validate(item)for item in state.get(_R)or[]];context=self._context(state);result=self._test_agent.review_patch(context,plan,issue,evidence,user_request=state.get(_J,''));count=int(state.get('review_count')or 0)+1;self.report_service.save_json(state[_C],state[_D],'review_result.json',result.model_dump(mode=_F));self._event(state,'review_done',f"TestAgent 预审查：{result.decision}",patch_id=plan.plan_id,mode=result.mode,semantic=result.semantic_review)
			feedback={'stage':'review','patch_id':plan.plan_id,'decision':result.decision,'summary':result.summary,'findings':result.findings,'required_changes':result.required_changes}if result.decision!='approved'else _B
			return{'review_result':result.model_dump(mode=_F),'review_count':count,'review_feedback':feedback,_E:self._merged_notes(state,[f"TestAgent 预审查：{result.summary}"]),_A:_B}
		except Exception as exc:logger.exception('TestAgent 预审查失败');return{_A:f"TestAgent 预审查失败：{type(exc).__name__}: {exc}"}
	def approval_gate(self,state:RepoPilotState)->dict[str,Any]:
		A='approval_required';plan_data=state.get(_V)
		if not plan_data:return{_A:'缺少 Patch 计划，无法审批。'}
		plan=RepairPlan.model_validate(plan_data);record=self.approval_service.get_approval(state[_C],state[_D])
		if record is _B or record.patch_id!=plan.plan_id:record=self.approval_service.request_approval(state[_C],state[_D],plan)
		self.report_service.update_task(state[_C],state[_D],status='awaiting_approval',approval_status='pending',patch_id=plan.plan_id);self._event(state,A,'Patch 等待用户审批',patch_id=plan.plan_id,files=[change.path for change in plan.changes]);decision=interrupt({'type':A,_C:state[_C],_D:state[_D],_c:plan.plan_id,_d:plan.patch_hash,'files':[change.path for change in plan.changes],'risks':plan.risks,'test_plan':plan.test_plan,'diff':plan.diff[:20000],'message':'请在审批页批准、拒绝或要求修改该 Patch。'})
		if isinstance(decision,dict):raw_decision=str(decision.get('decision')or decision.get('action')or'');comment=decision.get('comment')
		else:raw_decision=str(decision or'');comment=_B
		try:record=self.approval_service.record_decision(state[_C],state[_D],raw_decision,comment)
		except ApprovalError as exc:return{_A:str(exc),_I:_A}
		revision_count=int(state.get(_Q)or 0)
		if record.status=='revision_requested':revision_count+=1
		self.report_service.update_task(state[_C],state[_D],status=_K,approval_status=record.status);self._event(state,'approval_decided',f"用户审批：{record.status}",comment=comment);return{_I:record.status,'approval_comment':comment,_Q:revision_count,_E:self._merged_notes(state,[f"用户审批结果：{record.status}"+(f"（意见：{comment}）"if comment else'')])}
	def apply_patch(self,state:RepoPilotState)->dict[str,Any]:
		B='patch_apply_failed';A='applied'
		try:application=self.approval_service.apply(state[_C],state[_D]);self._event(state,'patch_applied',f"Patch 已应用：{application.patch_id}",files=application.files);self.report_service.update_task(state[_C],state[_D],status=_K,approval_status=A);return{_N:application.model_dump(mode=_F),_I:A,_E:self._merged_notes(state,[f"Patch 已应用到 working/：{", ".join(application.files)}"]),_A:_B}
		except StalePatchError as exc:self._event(state,'patch_stale',str(exc));return{_A:str(exc),_I:'stale',_E:self._merged_notes(state,[f"Patch 已过期，未应用：{exc}"])}
		except(PatchApplyError,ApprovalError)as exc:self._event(state,B,str(exc));return{_A:str(exc),_I:state.get(_I)or'approved',_E:self._merged_notes(state,[f"Patch 应用失败：{exc}"])}
		except Exception as exc:self._event(state,B,str(exc));return{_A:f"Patch 应用异常：{exc}"}
	def test_agent(self,state:RepoPilotState)->dict[str,Any]:
		try:
			plan_data=state.get(_V)
			if not plan_data:return{_A:'缺少 Patch 计划，无法验证。'}
			plan=RepairPlan.model_validate(plan_data);application=PatchApplication.model_validate(state[_N])if state.get(_N)else _B;context=self._context(state);round_number=int(state.get(_H)or 0)+1;output=self._test_agent.run(context,plan,application,round_number=round_number,user_request=state.get(_J,''));report=output.report;reports=[*(state.get(_M)or[]),report.model_dump(mode=_F)];retry_count=int(state.get(_H)or 0)
			if report.status==_G:retry_count+=1
			failure=_B
			if report.status==_G:failure={'round':round_number,_W:report.summary,'agent_notes':report.agent_notes,'commands':[command.model_dump(mode=_F)for command in report.commands if command.status in{_G,'timeout',_A}]}
			self._event(state,'validation_done',f"第 {round_number} 轮验证：{report.status}",summary=report.summary);self.report_service.update_task(state[_C],state[_D],status=_K,repair_round=round_number);return{_M:reports,_H:retry_count,_U:failure,_E:self._merged_notes(state,[f"第 {round_number} 轮验证：{report.summary}"]),_A:_B}
		except Exception as exc:logger.exception('TestAgent 失败');return{_A:f"TestAgent 失败：{type(exc).__name__}: {exc}"}
	def final_report(self,state:RepoPilotState)->dict[str,Any]:
		B='rejected';A='final_report';reports=state.get(_M)or[];validation_status=reports[-1].get('status')if reports else _B;task_type=state.get(_O,_P);error=state.get(_A);approval_status=state.get(_I)
		if task_type==_P:outcome=_G if error else'understood';summary=f"项目理解完成：{state.get(_Y,"")}，证据 {len(state.get(_R)or[])} 条。"if not error else f"项目理解失败：{error}"
		elif error and not state.get(_N):outcome=_G;summary=f"运行结束但未完成修复：{error}"
		elif (state.get('review_result')or{}).get('decision')=='rejected':outcome='review_rejected';summary='TestAgent 审查拒绝了 Patch，未进入用户审批，工作副本未修改。'
		elif (state.get('review_result')or{}).get('decision')=='needs_revision'and not state.get(_N):outcome='review_failed';summary='TestAgent 审查要求修改，已达到审查轮次上限，未进入应用。'
		elif approval_status==B:outcome=B;summary='用户拒绝了 Patch：工作副本未被修改，source/ 保持原始状态。'
		elif approval_status=='stale':outcome=_G;summary=f"Patch 已过期，未应用：{error or"目标文件 hash 发生变化"}"
		elif validation_status=='passed':outcome='verified';summary='Bug 修复已通过测试验证：Patch 已应用，工作副本与 source/ 隔离检查通过。'
		elif validation_status==_G:outcome='validation_failed';summary=f"验证失败，已达到最大修复轮次（{state.get(_H,0)} 轮）：{reports[-1].get(_W)if reports else""}"
		elif validation_status=='skipped'and state.get(_N):outcome='applied_unverified';summary='Patch 已应用，但项目没有可执行的测试命令，结果需人工验证。'
		elif error:outcome=_G;summary=f"运行失败：{error}"
		else:outcome=_G;summary='运行未产生可验证的修复结果。'
		try:report=self.report_service.finalize(state=state,outcome=outcome,summary=summary);self._event(state,A,'最终报告已生成',outcome=outcome,status=report.status);return{A:report.model_dump(mode=_F),_E:self._merged_notes(state,[])}
		except Exception as exc:logger.exception('生成最终报告失败');fallback={_D:state.get(_D),_C:state.get(_C),_O:task_type,'outcome':outcome,_W:summary,_A:f"报告保存失败：{exc}"};return{A:jsonable(fallback),_A:f"报告保存失败：{exc}"}