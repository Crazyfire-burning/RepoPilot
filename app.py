'RepoPilot 总览。'
from __future__ import annotations
_E='top_level_dirs'
_D='<div class="hair"></div>'
_C='project'
_B='project_id'
_A=True
import sys
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from repo_pilot.ui_helpers import format_time,get_services,hero,inject_css,language_text,page_link,selected_project_id,sidebar_nav,status_label
st.set_page_config(page_title='RepoPilot · 代码关系探索与协同修复',page_icon='◫',layout='wide')
inject_css()
sidebar_nav('home')
hero('RepoPilot','导入仓库，先探索架构、调用与数据流；需要时再由两个 Agent 诊断、审查和验证修复。')
services=get_services()
settings=services['settings']
projects=services[_C].list_projects()
runs=services['report'].list_all_runs()
pending=services['task'].list_pending_approvals()
current_id=selected_project_id()
pending_class=' attention'if pending else''
st.markdown(f'''
    <div class="ledger">
        <div><span>项目</span><strong>{len(projects)}</strong></div>
        <div><span>运行记录</span><strong>{len(runs)}</strong></div>
        <div><span>待审批</span><strong class="{pending_class.strip()}">{len(pending)}</strong></div>
        <div><span>运行模式</span><strong class="ledger-text">{"LLM"if settings.llm_enabled else"离线"}</strong></div>
    </div>
    ''',unsafe_allow_html=_A)
left,right=st.columns([1.05,1],gap='large')
with left:
	with st.container(border=_A,key='rp-panel-start'):
		st.markdown('### 从代码关系开始')
		if projects:
			if st.button('探索项目结构',type='primary',use_container_width=_A):st.switch_page('pages/5_Project_Explorer.py')
			st.caption('查看架构、函数调用和数据流；不需要先写 Prompt。')
		else:
			if st.button('导入第一个项目',type='primary',use_container_width=_A):st.switch_page('pages/1_Projects.py')
			st.caption('本机目录或浏览器上传，复制为只读 source/ 与 working/。')
		if pending:
			if st.button(f"审批待处理 Patch · {len(pending)}",use_container_width=_A):st.switch_page('pages/3_Approval.py')
			st.caption('修复是辅助闭环；批准前不会修改 working/。')
		st.markdown(_D,unsafe_allow_html=_A)
		page_link('pages/1_Projects.py',label='管理项目');st.caption('导入、切换、重建索引与查看测试命令。');st.markdown(_D,unsafe_allow_html=_A);page_link('pages/2_Workbench.py',label='AI 工作台（辅助）');st.caption('只处理 Bug 诊断与修复；项目理解请用「探索」。所有结论附带文件与行号证据。')
with right:
	with st.container(border=_A,key='rp-panel-runs'):
		st.markdown('### 最近运行')
		if not runs:st.caption('暂无运行记录。导入项目后从工作台开始。')
		else:st.dataframe([{'时间':format_time(item.get('created_at')),'任务':(item.get('user_request')or'')[:30],'状态':status_label(item.get('status'))}for item in runs[:6]],use_container_width=_A,hide_index=_A);page_link('pages/4_Reports.py',label='查看全部报告')
if projects:
	project=next((item for item in projects if item[_B]==current_id),projects[0])
	try:summary=services[_C].get_summary(project[_B])
	except Exception:summary={}
	entrypoints=summary.get('entrypoints')or[];commands=summary.get('test_commands')or[]
	with st.container(border=_A,key='rp-panel-project'):
		st.markdown('### 当前项目');st.markdown(f'''
            <div class="project-strip">
                <div><span>项目</span><b>{project.get("name","")}</b></div>
                <div><span>文件</span><b>{project.get("file_count",0)}</b></div>
                <div><span>符号</span><b>{summary.get("symbol_count",0)}</b></div>
                <div><span>入口 / 测试命令</span><b>{len(entrypoints)} / {len(commands)}</b></div>
            </div>
            ''',unsafe_allow_html=_A);caption=f"语言：{language_text(project.get("language_stats")or{})}"
		if project[_B]!=current_id:caption='最近更新的项目 · '+caption
		st.caption(caption)
	with st.container(border=_A,key='rp-panel-structure'):
		st.markdown('### 项目结构');cols=st.columns(3)
		with cols[0]:
			st.markdown('**顶层目录**')
			for directory in(summary.get(_E)or[])[:5]:st.caption(f"`{directory}`")
			if not summary.get(_E):st.caption('无')
		with cols[1]:
			st.markdown('**入口候选**')
			for entry in entrypoints[:3]:line=f":{entry.get("line")}"if entry.get('line')else'';st.caption(f"`{entry.get("path")}{line}`")
			if not entrypoints:st.caption('未识别')
		with cols[2]:
			st.markdown('**测试命令**')
			for command in commands[:3]:st.caption(command.get('label',command.get('command_id','')))
			if not commands:st.caption('未登记')
st.markdown('\n    <div class="flow">\n        <div><span>01</span><b>导入</b><p>source / working</p></div>\n        <div><span>02</span><b>架构</b><p>目录 / 文件 / import</p></div>\n        <div><span>03</span><b>调用与数据流</b><p>函数 / 参数 / 返回</p></div>\n        <div><span>04</span><b>修复</b><p>Patch / 审查 / 测试</p></div>\n    </div>\n    ',unsafe_allow_html=_A)
with st.expander('系统与边界',expanded=False):st.markdown(f"支持 Python、Java、JavaScript / TypeScript、C/C++ 的语法级索引。项目探索直接读取索引；修复为辅助闭环，source/ 只读，Patch 应用前校验文件 hash，测试只执行登记命令。\n\n数据目录：`{settings.workspace_root}`")