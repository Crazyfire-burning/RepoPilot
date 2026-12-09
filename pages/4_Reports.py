'报告与历史记录页。'
from __future__ import annotations
_W='diff_summary'
_V='agent_notes'
_U='stderr_tail'
_T='stdout_tail'
_S='answer'
_R='report_markdown'
_Q='failed'
_P='run_id'
_O='project_name'
_N='text'
_M='utf-8'
_L='事件日志'
_K='Patch'
_J='诊断与方案'
_I='最终报告'
_H='error'
_G='awaiting_approval'
_F='final_report'
_E='created_at'
_D='验证'
_C='project_id'
_B='status'
_A=True
import json,sys
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from repo_pilot.ui_helpers import approval_status_label,error_block,format_time,friendly_checks,get_services,hero,inject_css,page_link,render_evidence,render_validation_strip,sidebar_nav,status_label,validation_status_label
st.set_page_config(page_title='报告与历史 / RepoPilot',page_icon='◫',layout='wide')
inject_css()
sidebar_nav('reports')
hero('报告与历史','查看每次运行的事件、证据、Patch、审批与验证结果，并下载报告。')
services=get_services()
report_service=services['report']
manager=services['manager']
projects=services['project'].list_projects()
if not projects:st.info('还没有项目。请先在「项目管理」导入仓库。');page_link('pages/1_Projects.py',label='前往项目管理');st.stop()
project_names={item[_C]:item.get('name',item[_C])for item in projects}
filter_options={'全部项目':None}
filter_options.update({f"{item["name"]} / {item[_C]}":item[_C]for item in projects})
selected_filter=st.selectbox('项目筛选',list(filter_options),key='reports_project_filter')
filter_project=filter_options[selected_filter]
if filter_project:
	runs=report_service.list_runs(filter_project)
	for run in runs:run[_O]=project_names.get(filter_project,filter_project)
else:runs=report_service.list_all_runs()
if not runs:st.info('该范围内还没有运行记录。');st.stop()
runs.sort(key=lambda item:item.get(_E,''),reverse=_A)
labels={}
for item in runs:labels[f"{format_time(item.get(_E))} · {item.get(_O,"")} · {item.get(_P)} · {status_label(item.get(_B))}"]=item.get(_C),item.get(_P)
choice=st.selectbox('选择运行记录',list(labels),key='report_run_select')
project_id,run_id=labels[choice]
detail=report_service.get_run_detail(project_id,run_id)
task=detail.get('task')or{}
report=detail.get(_F)or{}
approval=detail.get('approval')or{}
plan=detail.get('plan')or{}
validation=detail.get('validation')or{}
meta=st.columns(4)
meta[0].metric('任务类型','Bug 修复'if task.get('task_type')=='bug_fix'else'项目理解')
meta[1].metric('运行状态',status_label(task.get(_B)))
meta[2].metric('审批',approval_status_label(approval.get(_B)))
meta[3].metric(_D,validation_status_label(validation.get(_B)))
st.caption(f"运行 `{run_id}` ｜ 创建 {format_time(task.get(_E))} ｜ 数据目录 `{detail.get("run_dir")}`")
if task.get(_B)==_G:st.info('该运行仍在等待审批，尚未生成最终报告。');page_link('pages/3_Approval.py',label='前往修复审批')
elif task.get(_B)==_Q and task.get(_H):error_block(task[_H],'运行失败')
elif not(detail.get(_R)or''):st.caption('该运行尚未生成最终报告。')
order=[_I,_J,_K,_D,_L]
if task.get(_B)==_G:order=[_J,_K,_I,_D,_L]
tabs=st.tabs(order)
tab_report=tabs[order.index(_I)]
tab_diagnosis=tabs[order.index(_J)]
tab_patch=tabs[order.index(_K)]
tab_validation=tabs[order.index(_D)]
tab_events=tabs[order.index(_L)]
with tab_report:
	markdown=detail.get(_R)or''
	if markdown:download_cols=st.columns([1,1,3]);download_cols[0].download_button('下载 Markdown',data=markdown.encode(_M),file_name=f"repopilot_report_{run_id}.md",mime='text/markdown',use_container_width=_A);download_cols[1].download_button('下载 JSON',data=json.dumps(report,ensure_ascii=False,indent=2).encode(_M),file_name=f"repopilot_report_{run_id}.json",mime='application/json',use_container_width=_A);st.markdown('---');st.markdown(markdown)
	elif task.get(_B)==_G:st.caption('审批完成后会生成最终报告。')
	else:st.caption('尚未生成最终报告。')
with tab_diagnosis:
	issues=detail.get('issues')or[]
	if issues:
		for issue in issues[:3]:st.markdown(f"### {issue.get("title","")}");st.markdown(f"- 严重程度：{issue.get("severity")} ｜ 置信度：{issue.get("confidence")}");st.markdown(f"- 相关文件：{", ".join(f"`{item}`"for item in issue.get("related_files")or[])}");st.markdown(f"- 根因假设：{issue.get("root_cause_hypothesis","")}")
	elif(detail.get(_F)or{}).get(_S):st.markdown(detail[_F][_S])
	else:st.caption('暂无诊断信息。')
	st.markdown('### 证据');render_evidence(detail.get('evidence')or[])
	if plan:
		st.markdown('### 修复方案');st.markdown(f"- 根因：{plan.get("root_cause","")}");st.markdown(f"- 方案：{plan.get("approach","")}");st.markdown('#### 风险')
		for risk in plan.get('risks')or[]:st.markdown(f"- {risk}")
		st.markdown('#### 测试计划')
		for item in plan.get('test_plan')or[]:st.markdown(f"- {item}")
with tab_patch:
	diff=detail.get('patch_diff')or''
	if diff:
		st.download_button('下载 patch.diff',data=diff.encode(_M),file_name=f"repopilot_{run_id}.diff",mime='text/x-diff');st.code(diff,language='diff')
		if plan:st.markdown('#### 文件 hash');st.dataframe([{'文件':change.get('path'),'原 hash':change.get('original_sha256'),'新 hash':change.get('new_sha256')}for change in plan.get('changes')or[]],use_container_width=_A,hide_index=_A)
		application=detail.get('application')
		if application:st.success(f"已应用：{", ".join(application.get("files")or[])}（{format_time(application.get("applied_at"))}）")
	else:st.caption('该运行没有生成 Patch。')
with tab_validation:
	if validation:
		render_validation_strip(validation);checks=validation.get('checks')or[]
		if checks:st.markdown('#### 检查项');st.dataframe(friendly_checks(checks),use_container_width=_A,hide_index=_A)
		commands=validation.get('commands')or[]
		if commands:
			st.markdown('#### 命令执行');st.dataframe([{'命令':command.get('label'),'状态':command.get(_B),'退出码':command.get('exit_code'),'耗时(ms)':command.get('duration_ms'),'argv':' '.join(command.get('argv')or[])}for command in commands],use_container_width=_A,hide_index=_A)
			for(index,command)in enumerate(commands):
				if command.get(_B)in{_Q,'timeout',_H}:
					with st.expander(f"失败输出：{command.get("label")}",expanded=index==0):
						if command.get(_T):st.code(command[_T],language=_N)
						if command.get(_U):st.code(command[_U],language=_N)
		if validation.get(_V):st.markdown('#### TestAgent 备注');st.code(validation[_V],language=_N)
		if validation.get(_W):
			with st.expander('工作副本 Diff 摘要'):st.code(validation[_W],language='diff')
	else:st.caption('该运行还没有验证报告。')
with tab_events:
	events=detail.get('events')or[]
	if events:
		st.caption(f"共 {len(events)} 条事件（events.jsonl）");st.dataframe([{'时间':format_time(event.get('ts')),'类型':event.get('type'),'消息':event.get('message')}for event in events[-200:]],use_container_width=_A,hide_index=_A)
		with st.expander('查看原始事件 JSON'):st.json(events[-50:])
	else:st.caption('暂无事件记录。')
st.caption('运行历史已合并到上方选择器；选择任意运行即可查看报告、证据、Patch 与验证结果。')