'Agent 工作台。'
from __future__ import annotations
_U='created_at'
_T='task_type'
_S='last_run_project'
_R='last_run_result'
_Q='complete'
_P='example_choice'
_O='user_request'
_N='awaiting_approval'
_M='bug_fix'
_L='自动判断'
_K='project'
_J='task'
_I='status'
_H='run_id'
_G=None
_F='error'
_E='Bug 修复'
_D='项目理解'
_C=False
_B='request_text'
_A=True
import sys,time
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from repo_pilot.ui_helpers import error_block,format_time,get_services,hero,inject_css,page_link,project_selector,render_evidence,render_flash,render_tool_trace,render_validation_strip,sidebar_nav,status_label
from repo_pilot.services.runtime_diagnostic import RuntimeDiagnosticService
st.set_page_config(page_title='AI 工作台 / RepoPilot',page_icon='◫',layout='wide')
inject_css()
sidebar_nav('workbench')
render_flash()
hero('AI 工作台（辅助）','需要诊断或修复时再进入；项目探索不需要写 Prompt。RepairAgent 生成 Patch，TestAgent 审查并验证。')
services=get_services()
task_service=services[_J]
settings=services['settings']
project_id=project_selector(key='workbench_project',sidebar=_C)
if not project_id:st.stop()
project=services[_K].get_project(project_id)
summary=services[_K].get_summary(project_id)
runtime_check=RuntimeDiagnosticService(settings,services['manager']).diagnose(project_id)
commands=services[_K].get_validation_commands(project_id)
test_names=[command.get('label',command.get('command_id',''))for command in commands if command.get('enabled',_A)]
test_text='、'.join(test_names[:3])if test_names else'未登记测试命令'
with st.expander('运行环境预检查',expanded=_C):
	st.caption('确定性检查，不安装依赖、不执行未知脚本；修复前先排除环境问题。')
	_env_cols=st.columns(3)
	for index,item in enumerate(runtime_check.get('checks')or[]):
		with _env_cols[index%3]:st.caption(f"**{item.get('name')}** · {item.get('status')}\n{item.get('detail')}")
	if runtime_check.get('warnings'):
		for warning in runtime_check['warnings'][:4]:st.warning(warning)
EXAMPLES={_D:['这个项目由哪些模块构成？各自负责什么？','程序入口在哪里？启动后会经过哪些模块？','项目的主要类和函数有哪些？请给出路径与行号。'],_E:['库存结算时出现 IndexError：calculate_total 计算总价值时多遍历了一次，请定位原因并修复。','购物车多次调用 add_item 后商品重复出现，疑似默认参数问题，请定位并修复。','登录输入正确密码仍然失败，请定位原因并给出修复方案。'],_L:['解释这个项目的目录结构和显式依赖关系。','结算报错 IndexError，请定位并修复。']}
def apply_example()->_G:
	A='_last_example';value=st.session_state.get(_P);previous=st.session_state.get(A);current=st.session_state.get(_B,'')
	if value=='自定义':
		if previous and current==previous:st.session_state[_B]=''
		st.session_state[A]=_G;return
	if not current.strip()or current==previous:st.session_state[_B]=value
	st.session_state[A]=value
with st.container(border=_A,key='rp-panel-workbench'):
	st.markdown('### 新建任务');left,right=st.columns([1.45,1],gap='large')
	with left:task_label=st.radio('任务类型',[_E],horizontal=_A,help='项目探索由「项目探索」页直接完成；这里只处理 Bug 诊断与修复。');task_type=_M;st.selectbox('示例任务（可选）',['自定义']+EXAMPLES[task_label],key=_P,on_change=apply_example);request=st.text_area('任务描述',key=_B,height=120,placeholder='例如：结算时报 IndexError，请定位原因并生成修复方案。')
	with right:
		st.markdown('#### 运行选项');use_mcp=st.toggle('通过 MCP Server 提供代码工具',value=_C,help='开启后，CodeAgent 的代码检索工具来自 Repo MCP Server。');mode_text='LLM 增强'if settings.llm_enabled else'离线确定性（无需 API Key）';st.caption(f"分析模式：**{mode_text}**");st.caption(f"预计 10–40 秒。批准后将执行：**{test_text}**")
		with st.expander('运行说明',expanded=_C):st.markdown('MCP Server 以本地 stdio 子进程运行，只暴露只读工具。\n\nBug 修复会先生成 Patch，暂停等待人工审批；批准后才修改 `working/`。')
	run_clicked=st.button('开始执行',type='primary',use_container_width=_A)
if run_clicked:
	if not(request or'').strip():st.error('请输入任务描述。')
	else:
		started=time.perf_counter()
		with st.status('Agent 正在执行...',expanded=_A)as status:
			progress_slot=st.empty();progress_slot.caption('Supervisor 正在分类并加载项目清单...')
			def on_node(node_name:str)->_G:progress_slot.caption(f"已完成节点：{node_name}")
			try:
				result=task_service.start_run(project_id,request.strip(),task_type=task_type,use_mcp=use_mcp,on_progress=on_node);elapsed=time.perf_counter()-started;st.write(f"执行完成，耗时 {elapsed:.1f}s。")
				if result.get(_N):status.update(label='已生成 Patch，等待审批',state=_Q)
				elif result.get(_F):status.update(label='运行结束（存在错误）',state=_F)
				else:status.update(label='执行完成',state=_Q)
				st.session_state[_R]=result;st.session_state[_S]=project_id;run_id=(result.get(_J)or{}).get(_H)
				if run_id:st.session_state['last_run_id']=run_id
				if result.get(_N)and run_id:st.session_state['selected_approval_run']=run_id
			except Exception as exc:status.update(label='执行失败',state=_F);error_block(exc,'执行失败')
def render_run_result(result:dict)->_G:
	G='notes';F='plan';E='answer';D='summary';C='diff';B='progress';A='evidence';task=result.get(_J)or{};state=result.get('state')or{};run_id=task.get(_H);status=task.get(_I);st.markdown('## 本次运行结果');cols=st.columns(4);cols[0].metric('任务类型',_E if task.get(_T)==_M else _D);cols[1].metric('状态',status_label(status));cols[2].metric('证据',len(state.get(A)or[]));cols[3].metric('模式','LLM'if state.get('mode')=='llm'else'离线');st.caption(f"运行 ID：`{run_id or"—"}`")
	if result.get(_F):error_block(result[_F],'运行失败')
	if result.get(B):st.caption('执行节点：'+' → '.join(result[B]))
	plan=state.get('repair_plan')
	if result.get(_N):
		st.warning('Patch 已生成，**工作副本尚未修改**。请前往「修复审批」查看 Diff、风险与测试计划后决定。')
		if plan:
			st.markdown('### 待审批 Patch');st.caption(f"Patch `{plan.get("plan_id")}` / 目标文件："+'、'.join(f"`{item["path"]}`"for item in plan.get('changes')or[]));st.code(plan.get(C,''),language=C);risk_col,test_col=st.columns(2)
			with risk_col:
				st.markdown('**风险**')
				for risk in plan.get('risks')or[]:st.markdown(f"- {risk}")
			with test_col:
				st.markdown('**测试计划**')
				for item in plan.get('test_plan')or[]:st.markdown(f"- {item}")
		page_link('pages/3_Approval.py',label='前往修复审批')
	if st.button('再次运行此任务',use_container_width=_C):st.session_state[_B]=task.get(_O)or st.session_state.get(_B,'');st.rerun()
	report=state.get('final_report')
	if report:st.success(report.get(D,'报告已生成。'));page_link('pages/4_Reports.py',label='查看完整报告与 Patch')
	tab_answer,tab_evidence,tab_tools,tab_plan=st.tabs(['分析结论','证据','工具调用','执行计划'])
	with tab_answer:
		if state.get(E):st.markdown(state[E])
		elif report:st.markdown(report.get(D,''))
		else:st.caption('暂无分析结论。')
		issue=state.get('issue')
		if issue:st.markdown('### 结构化 CodeIssue');st.json(issue,expanded=_C)
		validation=state.get('validation_reports')or[]
		if validation:
			st.markdown('### 验证结果');render_validation_strip(validation[-1]);latest=validation[-1]
			for check in latest.get('checks')or[]:st.markdown(f"- {check.get("name")}：{check.get(_I)} — {check.get("detail","")}")
	with tab_evidence:render_evidence(state.get(A)or[])
	with tab_tools:render_tool_trace(state.get('tool_trace')or[])
	with tab_plan:
		if state.get(F):
			for item in state[F]:st.markdown(f"**{item.get("step")}. {item.get("agent")}** — {item.get("action")}")
		else:st.caption('暂无计划。')
		if state.get(G):
			st.markdown('### 执行备注')
			for note in state[G]:st.caption(f"- {note}")
last_result=st.session_state.get(_R)
if last_result and st.session_state.get(_S)==project_id:render_run_result(last_result)
else:st.caption('填写任务描述后点击「开始执行」。')
st.markdown('---')
st.markdown('## 最近运行')
runs=task_service.list_runs(project_id)
if runs:
	st.dataframe([{'时间':format_time(item.get(_U)),'任务':(item.get(_O)or'')[:70],'类型':_E if item.get(_T)==_M else _D,'状态':status_label(item.get(_I)),'运行 ID':item.get(_H)}for item in runs[:15]],use_container_width=_A,hide_index=_A);labels={f"{format_time(item.get(_U))} · {status_label(item.get(_I))} · {item.get(_H)}":item for item in runs[:15]};selected=st.selectbox('选择历史运行以载入任务',list(labels),key='history_run_select')
	if st.button('载入所选任务',use_container_width=_C):st.session_state[_B]=labels[selected].get(_O)or'';st.rerun()
else:st.caption('还没有运行记录。')