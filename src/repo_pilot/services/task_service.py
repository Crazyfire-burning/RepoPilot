'任务服务：启动/恢复 LangGraph 运行，持久化 Run 记录。'
from __future__ import annotations
_T='pending'
_S='retry_count'
_R='repair_plan'
_Q='run_id'
_P='project_id'
_O='approval'
_N='json'
_M='failed'
_L='approval_status'
_K=False
_J='task'
_I='final_report'
_H='patch_id'
_G='task_type'
_F='bug_fix'
_E='understand'
_D='status'
_C='awaiting_approval'
_B='error'
_A=None
import sqlite3
from contextlib import contextmanager
from typing import Any,Iterator
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from repo_pilot.config import Settings,get_settings
from repo_pilot.graph.workflow import build_workflow
from repo_pilot.indexing.index_builder import build_index
from repo_pilot.services.approval_service import ApprovalService
from repo_pilot.services.report_service import ReportService
from repo_pilot.utils.hashing import new_id
from repo_pilot.utils.logging import EventLogger,get_logger,jsonable
from repo_pilot.workspace.manager import ProjectNotFoundError,WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata
logger=get_logger(_J)
class TaskServiceError(Exception):0
class TaskService:
	def __init__(self,settings:Settings|_A=_A,manager:WorkspaceManager|_A=_A,report_service:ReportService|_A=_A,approval_service:ApprovalService|_A=_A)->_A:self.settings=settings or get_settings();self.manager=manager or WorkspaceManager(self.settings);self.report_service=report_service or ReportService(self.settings,self.manager);self.approval_service=approval_service or ApprovalService(self.settings,self.manager)
	def start_run(self,project_id:str,request:str,task_type:str='auto',*,use_mcp:bool=_K,on_progress:Any=_A)->dict[str,Any]:
		request=(request or'').strip()
		if not request:raise TaskServiceError('任务描述不能为空')
		if task_type not in{'auto',_E,_F}:raise TaskServiceError(f"未知任务类型：{task_type}")
		try:metadata=read_project_metadata(self.manager.get_project_root(project_id))
		except(FileNotFoundError,ProjectNotFoundError)as exc:raise TaskServiceError(f"项目不存在：{project_id}")from exc
		manifest_path=self.manager.get_project_root(project_id)/'index'/'manifest.json'
		if not manifest_path.exists():
			try:build_index(project_id,self.settings)
			except Exception as exc:raise TaskServiceError(f"项目索引不可用，无法启动任务：{exc}")from exc
		run_id=new_id('run-',10);run_dir=self.manager.create_run_dir(project_id,run_id);record=self.report_service.create_task(project_id=project_id,run_id=run_id,request=request,task_type=task_type if task_type in{_E,_F}else _E,mode=self.settings.effective_mode,max_repair_rounds=self.settings.max_repair_rounds);EventLogger(run_dir).log('run_started','运行已启动',request=request,task_type=task_type,mode=self.settings.effective_mode);initial_state={_P:project_id,_Q:run_id,'user_request':request,_G:task_type if task_type in{_E,_F}else'','project_name':metadata.name,'mode':self.settings.effective_mode,'use_mcp':bool(use_mcp),'max_repair_rounds':self.settings.max_repair_rounds,'max_revisions':5,'plan':[],'evidence':[],'issues':[],'issue':_A,'tool_trace':[],'notes':[],'answer':'',_R:_A,_H:_A,'patch_path':_A,'patch_hash':_A,_L:'none','approval_comment':_A,'application':_A,'validation_reports':[],'validation_failure':_A,_S:0,'revision_count':0,'attempted_rules':[],_I:_A,_B:_A};return self._execute(project_id,run_id,initial=initial_state,on_progress=on_progress)
	def resume_run(self,project_id:str,run_id:str,decision:str,comment:str|_A=_A,on_progress:Any=_A)->dict[str,Any]:
		if decision not in{'approve','reject','revise'}:raise TaskServiceError(f"未知审批决定：{decision}")
		task=self.report_service.read_task(project_id,run_id)
		if task is _A:raise TaskServiceError('运行记录不存在')
		if task.status!=_C:raise TaskServiceError(f"该运行当前状态为 {task.status}，不在等待审批")
		EventLogger(self.manager.get_run_dir(project_id,run_id)).log('approval_resume',f"收到审批决定：{decision}",comment=comment);return self._execute(project_id,run_id,resume={'decision':decision,'comment':comment},on_progress=on_progress)
	@contextmanager
	def _graph(self)->Iterator[Any]:
		self.settings.workspace_root.mkdir(parents=True,exist_ok=True);connection=sqlite3.connect(str(self.settings.checkpoints_db),check_same_thread=_K)
		try:saver=SqliteSaver(connection);saver.setup();yield build_workflow(saver,self.settings)
		finally:connection.close()
	def _execute(self,project_id:str,run_id:str,*,initial:dict[str,Any]|_A=_A,resume:dict[str,Any]|_A=_A,on_progress:Any=_A)->dict[str,Any]:
		B='progress';A='state';run_dir=self.manager.get_run_dir(project_id,run_id);event_logger=EventLogger(run_dir);config={'configurable':{'thread_id':run_id},'recursion_limit':80};progress:list[str]=[]
		try:
			with self._graph()as graph:
				if resume is not _A:
					snapshot=graph.get_state(config)
					if not snapshot.values:raise TaskServiceError('找不到可恢复的运行状态（检查点可能已被清理），请重新发起任务')
					stream_input:Any=Command(resume=resume)
				else:stream_input=initial
				for chunk in graph.stream(stream_input,config=config,stream_mode='updates'):
					if not isinstance(chunk,dict):continue
					for node_name in chunk:
						if node_name.startswith('__'):continue
						progress.append(node_name);event_logger.log('node_finished',node_name)
						try:
							if on_progress:on_progress(node_name)
						except Exception:0
				snapshot=graph.get_state(config);values=dict(snapshot.values or{});has_interrupt=any(getattr(task,'interrupts',_A)for task in getattr(snapshot,'tasks',[]))
				if not has_interrupt and not values.get(_I):current=self.report_service.read_task(project_id,run_id);has_interrupt=bool(current and current.status==_C)
		except TaskServiceError as exc:self.report_service.update_task(project_id,run_id,status=_M,error=str(exc));event_logger.error(str(exc));raise
		except Exception as exc:logger.exception('工作流执行失败');message=f"{type(exc).__name__}: {exc}";self.report_service.update_task(project_id,run_id,status=_M,error=message);event_logger.error(message);failed_task=self.report_service.read_task(project_id,run_id);return{_J:failed_task.model_dump(mode=_N)if failed_task else _A,A:{},_C:_K,B:progress,_B:message}
		values.pop('__interrupt__',_A);task=self._sync_task(project_id,run_id,values,has_interrupt);return{_J:task.model_dump(mode=_N)if task else _A,A:jsonable(values),_C:has_interrupt,B:progress,_B:values.get(_B)}
	def _sync_task(self,project_id:str,run_id:str,values:dict[str,Any],has_interrupt:bool):
		task=self.report_service.read_task(project_id,run_id)
		if task is _A:return
		updates:dict[str,Any]={}
		if values.get(_G)in{_E,_F}:updates[_G]=values[_G]
		if values.get(_H):updates[_H]=values[_H]
		if values.get(_R):updates['repair_round']=int(values.get(_S)or 0)
		if has_interrupt:updates[_D]=_C;updates[_L]=_T
		elif values.get(_I):report=values[_I];updates[_D]=report.get(_D)or task.status;updates[_L]=report.get(_O,{}).get(_D)if isinstance(report.get(_O),dict)else task.approval_status;updates['final_report_path']='final_report.md'
		elif values.get(_B):updates[_D]=_M;updates[_B]=values[_B]
		if updates:task=self.report_service.update_task(project_id,run_id,**updates)
		return task
	def get_task(self,project_id:str,run_id:str):return self.report_service.read_task(project_id,run_id)
	def list_runs(self,project_id:str)->list[dict[str,Any]]:return self.report_service.list_runs(project_id)
	def list_pending_approvals(self,project_id:str|_A=_A)->list[dict[str,Any]]:
		projects=[project_id]if project_id else[item[_P]for item in self.manager.list_projects()];pending:list[dict[str,Any]]=[]
		for current in projects:
			for run in self.report_service.list_runs(current):
				if run.get(_D)==_C:
					approval=self.approval_service.get_approval(current,run[_Q])
					if approval and approval.status==_T:item=dict(run);item[_O]=approval.model_dump(mode=_N);pending.append(item)
		pending.sort(key=lambda item:item.get('created_at',''),reverse=True);return pending