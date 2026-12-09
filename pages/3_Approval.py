'修复审批页：查看 Patch、批准 / 拒绝 / 要求修改。'
from __future__ import annotations
_b='related_files'
_a='回滚本次 Patch'
_Z='apply_error'
_Y='comment'
_X='revise'
_W='original_sha256'
_V='test_plan'
_U='changes'
_T='last_decided_run'
_S='created_at'
_R='project'
_Q='primary'
_P='root_cause'
_O='deletions'
_N='additions'
_M='---'
_L='user_request'
_K='task'
_J='approval'
_I=None
_H='diff'
_G='path'
_F='selected_approval_run'
_E=False
_D='status'
_C='run_id'
_B='project_id'
_A=True
import sys
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from repo_pilot.ui_helpers import approval_status_label,error_block,flash,format_time,friendly_checks,get_services,hero,inject_css,page_link,render_flash,render_validation_strip,rollback_application,sidebar_nav,status_label,validation_status_label
st.set_page_config(page_title='修复审批 / RepoPilot',page_icon='◫',layout='wide')
inject_css()
sidebar_nav(_J)
render_flash()
hero('修复审批','Patch 批准前不改 working/；批准时校验 hash，应用后由 TestAgent 验证。')
services=get_services()
task_service=services[_K]
report_service=services['report']
approval_service=services[_J]
manager=services['manager']
projects=services[_R].list_projects()
project_names={item[_B]:item.get('name',item[_B])for item in projects}
pending=task_service.list_pending_approvals()
st.markdown('## 待审批 Patch')
if pending:
	labels={}
	for item in pending:project_name=project_names.get(item[_B],item[_B]);labels[f"{format_time(item.get(_S))} · {project_name} · {(item.get(_L)or"")[:32]} · {item[_C]}"]=item[_B],item[_C]
	options=list(labels);preferred=st.session_state.get(_F);default_index=0
	if preferred:
		for(index,label)in enumerate(options):
			if labels[label][1]==preferred:default_index=index;break
	choice=st.selectbox('选择待审批运行',options,index=default_index);project_id,run_id=labels[choice];st.session_state[_F]=run_id
else:
	project_id=_I;run_id=st.session_state.get(_T)or st.session_state.get(_F)
	if run_id:
		for item in projects:
			if any(run.get(_C)==run_id for run in report_service.list_runs(item[_B])):project_id=item[_B];break
	if not run_id or not project_id:st.info('当前没有等待审批的 Patch。Bug 修复任务生成 Patch 后会在这里等待你的决定。');page_link('pages/2_Workbench.py',label='前往 Agent 工作台');st.stop()
detail=report_service.get_run_detail(project_id,run_id)
task=detail.get(_K)or{}
approval=detail.get(_J)or{}
plan=detail.get('plan')or{}
issues=detail.get('issues')or[]
issue=issues[0]if issues else _I
review=detail.get('review_result')or{}
if review:
	with st.container(border=_A,key='rp-panel-review'):
		st.markdown('#### TestAgent 预审查')
		decision=review.get('decision','—');semantic=bool(review.get('semantic_review'))
		st.caption(f"结论：**{decision}** ｜ 模式：{'语义审查'if semantic else'仅规则审查（未调用 LLM）'}")
		if review.get('summary'):st.markdown(review['summary'])
		for finding in(review.get('findings')or[])[:6]:st.caption(f"- {finding}")
		if review.get('required_changes'):
			st.markdown('**要求修改**')
			for item in review['required_changes'][:6]:st.caption(f"- {item}")
		if not semantic:st.warning('该 Patch 只经过规则审查，语义交叉审查不可用；人工审批仍是最终控制点。')
else:
	st.caption('该运行没有 TestAgent 预审查记录（可能由旧版本工作流生成）。')
st.markdown(_M)
st.caption(f"项目：{project_names.get(project_id,project_id)} ｜ 运行 `{run_id}` ｜ {format_time(task.get(_S))}")
meta=st.columns(2)
meta[0].metric('任务类型','Bug 修复')
meta[1].metric('当前状态',status_label(task.get(_D)))
st.caption(f"审批状态：**{approval_status_label(approval.get(_D))}** ｜ 运行说明：{task.get(_L,"")}")
changes=plan.get(_U)or[]
target_files=[change.get(_G,'')for change in changes]
additions=sum(int(change.get(_N)or 0)for change in changes)
deletions=sum(int(change.get(_O)or 0)for change in changes)
test_plan=plan.get(_V)or[]
registered=services[_R].get_validation_commands(project_id)
registered_names=[item.get('label',item.get('command_id',''))for item in registered if item.get('enabled',_A)]
working=manager.working_access(project_id)
mismatches:list[str]=[]
current_hashes:dict[str,str]={}
for change in changes:
	rel=change.get(_G);expected=change.get(_W)
	try:
		from repo_pilot.utils.hashing import hash_text;current=hash_text(working.read_text(rel));current_hashes[rel]=current
		if expected and current!=expected:mismatches.append(rel)
	except Exception as exc:mismatches.append(f"{rel}（读取失败：{exc}）")
if approval.get(_D)=='pending':
	with st.container(border=_A,key='rp-panel-gate'):
		st.markdown('#### 审批决定');st.markdown(f"**将修改：** {"、".join(f"`{path}`"for path in target_files)or"—"}  \n**变更规模：** +{additions} / −{deletions} ｜ **测试：** {"、".join(registered_names[:3])if registered_names else"、".join(test_plan[:3])if test_plan else"未登记"}")
		if plan.get(_P):st.caption(f"根因：{plan[_P]}")
		if mismatches:st.error('目标文件已变化，旧 Patch 将拒绝应用：'+'、'.join(f"`{item}`"for item in mismatches))
		else:st.caption('目标文件未被修改（hash 与生成 Patch 时一致）。这只证明文件没变，不代表修复正确。')
		with st.expander('查看 hash 与变更摘要',expanded=_E):st.dataframe([{'文件':change.get(_G),'原 hash':(change.get(_W)or'—')[:16],'当前 hash':(current_hashes.get(change.get(_G),'—')or'—')[:16],'新增':change.get(_N,0),'删除':change.get(_O,0)}for change in changes],use_container_width=_A,hide_index=_A)
		comment=st.text_area('审批意见（要求修改时必填）',key=f"approval_comment_{run_id}",height=82,placeholder='补充说明或修改要求');confirmed=st.checkbox('我已查看目标文件、变更规模与测试计划',key=f"approve_confirm_{run_id}");reject_confirmed=st.checkbox('拒绝会结束本次运行，我确认',key=f"reject_confirm_{run_id}");cols=st.columns([1.4,1,1]);approve=cols[0].button('批准并应用',type=_Q,use_container_width=_A,disabled=bool(mismatches)or not confirmed);reject=cols[1].button('拒绝',use_container_width=_A,disabled=not reject_confirmed);revise=cols[2].button('要求修改',use_container_width=_A);st.caption('批准后会应用 Patch 到 working/ 并执行已登记测试；source/ 始终只读。')
		for(decision,clicked)in{'approve':approve,'reject':reject,_X:revise}.items():
			if not clicked:continue
			if decision==_X and not(comment or'').strip():st.error('要求修改时请填写具体修改要求。');continue
			try:
				with st.status('正在应用 Patch 并执行测试...',expanded=_A)as status:
					progress_slot=st.empty()
					def on_node(node_name:str)->_I:progress_slot.caption(f"已完成节点：{node_name}")
					result=task_service.resume_run(project_id,run_id,decision,comment or _I,on_progress=on_node);status.update(label='审批后续步骤已完成',state='complete')
				new_task=result.get(_K)or{};st.session_state[_T]=run_id;st.session_state[_F]=run_id
				if result.get('error'):error_block(result['error'],'审批已提交，但后续步骤出错')
				elif result.get('awaiting_approval'):flash('已要求修改：RepairAgent 生成了新的 Patch 版本，请重新审批。')
				else:flash(f"审批完成，运行状态：{status_label(new_task.get(_D))}。")
				st.rerun()
			except Exception as exc:error_block(exc,'审批操作失败')
		if plan.get(_H):
			with st.expander('查看完整 Diff',expanded=_E):st.code(plan[_H],language=_H)
else:
	st.markdown('#### 审批结果');st.caption(f"审批状态：**{approval_status_label(approval.get(_D))}** ｜ 决定时间：{format_time(approval.get("decided_at"))}")
	if approval.get(_Y):st.caption(f"审批意见：{approval[_Y]}")
	if approval.get(_Z):error_block(approval[_Z],'应用错误')
	application=detail.get('application')
	if application:
		st.success(f"Patch 已应用（{format_time(application.get("applied_at"))}），文件：{", ".join(application.get("files")or[])}")
		with st.expander(_a,expanded=_E):
			st.caption('从本次应用前的备份恢复被修改文件，并重建索引。运行记录会保留。')
			if st.button(_a,type=_Q,key='rollback_patch'):
				try:restored=rollback_application(project_id,run_id);flash(f"已从备份恢复 {restored} 个文件，并重建索引。");st.rerun()
				except Exception as exc:error_block(exc,'回滚失败')
		page_link('pages/1_Projects.py',label='前往项目管理重置工作副本')
	validation=detail.get('validation')or{}
	if validation:
		st.markdown('#### 验证结果');render_validation_strip(validation);checks=validation.get('checks')or[]
		if checks:
			with st.expander('查看检查项',expanded=_E):st.dataframe(friendly_checks(checks),use_container_width=_A,hide_index=_A)
	page_link('pages/4_Reports.py',label='查看完整报告');remaining=[item for item in task_service.list_pending_approvals()if item.get(_C)!=run_id]
	if remaining:
		if st.button(f"下一个待审批 · {len(remaining)}",type=_Q):st.session_state[_F]=remaining[0][_C];st.rerun()
st.markdown(_M)
if issue:
	st.markdown('#### 问题诊断');st.markdown(f"**{issue.get("title","")}**")
	with st.expander('查看诊断假设与相关文件',expanded=_E):
		st.markdown(issue.get('root_cause_hypothesis')or issue.get('summary')or'')
		if issue.get(_b):st.caption('相关文件：'+'、'.join(f"`{item}`"for item in issue[_b]))
if plan:
	st.markdown('#### 修复方案');st.caption(f"根因：{plan.get(_P,"")}");st.caption(f"方案：{plan.get("approach","")}");st.dataframe([{'文件':change.get(_G),'新增':change.get(_N,0),'删除':change.get(_O,0),'说明':change.get('explanation','')}for change in plan.get(_U)or[]],use_container_width=_A,hide_index=_A)
	with st.expander('Patch Diff',expanded=_E):st.code(plan.get(_H,''),language=_H)
	risk_col,test_col=st.columns(2)
	with risk_col:
		st.markdown('**风险**')
		for risk in plan.get('risks')or[]:st.caption(f"- {risk}")
	with test_col:
		st.markdown('**测试计划**')
		for item in plan.get(_V)or[]:st.caption(f"- {item}")
st.markdown(_M)
st.markdown('## 最近审批记录')
recent=[]
for project in projects:
	pname=project.get('name',project[_B])
	for run in report_service.list_runs(project[_B])[:20]:
		record=approval_service.get_approval(project[_B],run[_C])
		if record:recent.append({'项目':pname,'任务':(run.get(_L)or'')[:46],'审批状态':approval_status_label(record.status),'运行状态':status_label(run.get(_D)),'时间':format_time(record.decided_at or record.requested_at)})
if recent:recent.sort(key=lambda item:item['时间'],reverse=_A);st.dataframe(recent[:20],use_container_width=_A,hide_index=_A)
else:st.caption('还没有审批记录。')