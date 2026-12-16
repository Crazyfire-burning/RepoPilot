'项目管理页。'
from __future__ import annotations
_P='项目名称（可选）'
_O='truncated'
_N='description'
_M='created_at'
_L='language_stats'
_K='index_status'
_J='children'
_I='enabled'
_H='mcp_selftest'
_G='primary'
_F='command_id'
_E='selected_project_id'
_D='project_id'
_C='name'
_B=None
_A=True
import html,sys
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from repo_pilot.language.registry import display_name
from repo_pilot.ui_helpers import error_block,flash,format_bytes,format_time,get_services,hero,inject_css,language_text,lexer_for,page_link,render_flash,sidebar_nav,status_label
st.set_page_config(page_title='项目管理 / RepoPilot',page_icon='◫',layout='wide')
inject_css()
sidebar_nav('projects')
render_flash()
hero('项目管理','导入、切换和管理仓库。source/ 只读，working/ 用于修复。')
services=get_services()
project_service=services['project']
manager=services['manager']
projects=project_service.list_projects()
def _render_tree_html(node:dict,*,budget:list[int]|_B=_B,depth:int=0)->str:
	'静态文件树 HTML（避免为每个文件创建 Streamlit 控件）。'
	if budget is _B:budget=[400]
	if budget[0]<=0:return''
	budget[0]-=1;children=node.get(_J)or[]
	if not children:return''
	parts=["<ul style='list-style:none;padding-left:1.05rem;margin:.15rem 0'>"]
	for child in children:
		if budget[0]<=0:parts.append('<li>…</li>');break
		name=html.escape(child[_C])
		if child.get('type')=='dir':parts.append(f"<li><b>{name}</b>{_render_tree_html(child,budget=budget,depth=depth+1)}</li>")
		else:parts.append(f"<li>{name}</li>")
	parts.append('</ul>');return''.join(parts)
st.markdown('## 当前项目')
if projects:
	labels={f"{item[_C]} / {item[_D]}":item[_D]for item in projects};current=st.session_state.get(_E);default_index=next((index for(index,item)in enumerate(projects)if item[_D]==current),0);choice=st.selectbox('选择项目',list(labels),index=default_index,key='projects_page_select');project_id=labels[choice];st.session_state[_E]=project_id
	try:project=project_service.get_project(project_id);summary=project_service.get_summary(project_id)
	except Exception as exc:error_block(exc,'读取项目失败');st.stop()
	metrics=st.columns(4);metrics[0].metric('文件数',project.get('file_count',0));metrics[1].metric('代码行',summary.get('total_lines',0));metrics[2].metric('符号数',summary.get('symbol_count',0));metrics[3].metric('索引状态',{'ready':'就绪','error':'失败','none':'未建立'}.get(project.get(_K,'none'),project.get(_K)));st.caption(f"语言构成：{language_text(project.get(_L)or{})} ｜ 大小：{format_bytes(project.get("total_bytes",0))} ｜ 导入时间：{format_time(project.get(_M))} ｜ 运行次数：{project.get("run_count",0)}");action_cols=st.columns([1.1,1.1,1.,1.])
	if action_cols[0].button('重建索引',use_container_width=_A):
		try:
			with st.spinner('重建索引...'):project_service.reindex(project_id)
			flash('索引已重建。');st.rerun()
		except Exception as exc:error_block(exc,'重建索引失败')
	with action_cols[1].popover('重置工作副本',use_container_width=_A):
		st.warning('将丢弃 working/ 中的全部修改，从 source/ 重新复制。')
		if st.button('确认重置',type=_G,key='confirm_reset'):
			try:project_service.reset_working_copy(project_id);flash('工作副本已重置为 source/ 基线。');st.rerun()
			except Exception as exc:error_block(exc,'重置失败')
	with action_cols[2].popover('更多操作',use_container_width=_A):
		st.markdown('**MCP 工具自检**')
		if st.button('运行自检',key='mcp_selftest_button',use_container_width=_A):
			try:
				from repo_pilot.mcp.client import mcp_selftest
				with st.spinner('启动 Repo MCP Server 并发现工具...'):result=mcp_selftest(project_id,services['settings'])
				st.session_state[_H]=result
			except Exception as exc:error_block(exc,'MCP 自检失败')
		if st.session_state.get(_H):
			result=st.session_state[_H];calls=result.get('calls')or[];failed=[call for call in calls if not call.get('ok')];st.caption(f"发现 {len(result.get("tools",[]))} 个工具，{len(failed)} 个调用失败。")
			for tool in(result.get('tools')or[])[:8]:st.caption(f"`{tool[_C]}` — {tool.get(_N,"")[:64]}")
			with st.expander('原始 MCP 结果',expanded=False):st.json(result)
		st.markdown('<div class="hair"></div>',unsafe_allow_html=_A);st.markdown('**删除项目**');st.caption('永久删除 source/、working/、索引与全部运行记录。');confirm=st.checkbox('我确认删除',key='confirm_delete_checkbox')
		if st.button('删除项目',type=_G,disabled=not confirm,key='confirm_delete'):
			try:project_service.delete_project(project_id);st.session_state.pop(_E,_B);flash('项目已删除。');st.rerun()
			except Exception as exc:error_block(exc,'删除失败')
	with action_cols[3]:st.caption('下一步');page_link('pages/5_Project_Explorer.py',label='开始探索')
	tab_overview,tab_files,tab_tests=st.tabs(['概览','文件与代码','测试命令'])
	with tab_overview:
		left,right=st.columns([1.3,1],gap='large')
		with left:
			st.markdown('### 语言统计');stats_rows=[{'语言':display_name(language),'文件数':count}for(language,count)in sorted((project.get(_L)or{}).items(),key=lambda item:-item[1])]
			if stats_rows:st.dataframe(stats_rows,use_container_width=_A,hide_index=_A)
			else:st.caption('未识别到语言文件。')
			st.markdown('### 目录概览')
			for directory in summary.get('top_level_dirs')or[]:st.markdown(f"- `{directory}`")
		with right:
			st.markdown('### 入口候选');entrypoints=summary.get('entrypoints')or[]
			if entrypoints:
				for entry in entrypoints[:10]:
					location=entry.get('path','')
					if entry.get('line'):location+=f":{entry["line"]}"
					st.markdown(f"- `{location}` — {entry.get(_N)or entry.get(_C)} （置信度 {entry.get("confidence")}）")
			else:st.caption('未识别到入口。')
			st.markdown('### 索引警告');warnings=project.get('warnings')or[]
			if warnings:
				for warning in warnings[:8]:st.caption(f"{warning}")
			else:st.caption('无。')
		latest_run=project.get('latest_run')
		if latest_run:st.markdown('### 最近一次运行');st.markdown(f"- 任务：{(latest_run.get("user_request")or"")[:120]}\n- 状态：**{status_label(latest_run.get("status"))}**\n- 时间：{format_time(latest_run.get(_M))}")
	with tab_files:
		try:tree_info=project_service.get_file_tree(project_id)
		except Exception as exc:error_block(exc,'读取文件树失败');tree_info={'tree':{_J:[]},_O:False}
		file_paths=sorted([rel for(rel,_path)in manager.working_access(project_id).iter_files()],key=str.lower);left,right=st.columns([1,1.35],gap='large')
		with left:
			st.markdown('### 文件树');st.markdown(f'<div style="max-height:520px;overflow:auto;font-size:.86rem;line-height:1.55">{_render_tree_html(tree_info["tree"])}</div>',unsafe_allow_html=_A)
			if tree_info.get(_O):st.caption('文件树过大，已截断显示。')
		with right:
			st.markdown('### 代码预览')
			if not file_paths:st.caption('项目中没有可展示的文本文件。')
			else:
				preview_path=st.selectbox('选择文件',file_paths,key='preview_select')
				try:preview=project_service.get_file_preview(project_id,preview_path)
				except Exception as exc:error_block(exc,'读取文件失败');preview=_B
				if preview:
					st.caption(f"`{preview_path}`")
					if preview.get('binary'):st.info('二进制文件，不展示内容。')
					else:st.code(preview.get('content',''),language=lexer_for(preview.get('language','')),line_numbers=_A)
	with tab_tests:
		st.markdown('### 已登记的测试 / 检查命令');st.caption('TestAgent 只会执行这里登记且启用的命令；使用参数数组启动，不经过 shell。');commands=project_service.get_validation_commands(project_id)
		if not commands:st.info('尚未登记命令。可点击下方「刷新自动发现」。')
		enabled_updates:dict[str,bool]={}
		for command in commands:columns=st.columns([.35,2.4,3.2,1]);enabled_updates[command[_F]]=columns[0].checkbox('启用',value=command.get(_I,_A),key=f"cmd-enable-{command[_F]}",label_visibility='collapsed');columns[1].markdown(f"**{command["label"]}**  \n`{command["kind"]}` / 超时 {command["timeout"]}s");columns[2].code(' '.join(command['argv']),language='text');columns[3].caption('用户登记'if command.get('source')=='user'else'自动发现')
		button_cols=st.columns([1,1])
		if button_cols[0].button('保存启用状态',type=_G):
			try:updated=[{**command,_I:enabled_updates.get(command[_F],command.get(_I,_A))}for command in commands];project_service.set_validation_commands(project_id,updated);flash('测试命令配置已保存。');st.rerun()
			except Exception as exc:error_block(exc,'保存失败')
		if button_cols[1].button('刷新自动发现'):
			try:project_service.refresh_test_commands(project_id);flash('已重新发现测试命令。');st.rerun()
			except Exception as exc:error_block(exc,'刷新失败')
		st.markdown('#### 发现但未登记的候选')
		try:discovered=project_service.discover_validation_commands(project_id)
		except Exception:discovered=[]
		registered_ids={command[_F]for command in commands};candidates=[item for item in discovered if item[_F]not in registered_ids]
		if candidates:st.dataframe([{'ID':item[_F],'说明':item['label'],'命令':' '.join(item['argv']),'类型':item['kind']}for item in candidates],use_container_width=_A,hide_index=_A)
		else:st.caption('没有新的候选命令。')
with st.expander('导入新项目',expanded=not projects):
	tab_local,tab_upload,tab_demo=st.tabs(['本机目录','上传目录','内置演示项目'])
	with tab_local:
		with st.form('import_local_form'):path=st.text_input('本机项目路径',placeholder='D:\\projects\\my_python_app');name=st.text_input(_P,placeholder='留空则使用目录名');submitted=st.form_submit_button('导入并建立索引',type=_G)
		if submitted:
			if not path.strip():st.error('请输入项目路径。')
			else:
				try:
					with st.spinner('正在复制项目、生成 working/ 并建立索引...'):metadata=project_service.import_local_directory(path.strip(),name.strip()or _B)
					st.session_state[_E]=metadata[_D];flash(f"项目「{metadata[_C]}」导入完成。下一步：到项目探索查看架构、调用和数据流。");st.rerun()
				except Exception as exc:error_block(exc,'导入失败')
	with tab_upload:
		uploaded=st.file_uploader('选择整个项目文件夹（保留相对路径）',accept_multiple_files='directory',key='directory_upload');upload_name=st.text_input(_P,key='upload_name')
		if uploaded:st.caption(f"已选择 {len(uploaded)} 个文件；上传路径会经过安全校验，拒绝绝对路径与 `..`。")
		if st.button('上传并导入',type=_G,disabled=not uploaded):
			try:
				with st.spinner('正在校验路径、写入 source/ 并建立索引...'):metadata=project_service.import_uploaded_directory(uploaded,upload_name.strip()or _B)
				st.session_state[_E]=metadata[_D];flash(f"项目「{metadata[_C]}」导入完成。下一步：到项目探索查看架构、调用和数据流。");st.rerun()
			except Exception as exc:error_block(exc,'上传导入失败')
	with tab_demo:
		demo_root=ROOT/'demo_projects';demos=sorted([item for item in demo_root.iterdir()if item.is_dir()])if demo_root.exists()else[]
		if not demos:st.info('未找到 demo_projects/ 目录。')
		else:
			st.caption('内置演示仓库覆盖四种语言、两个可验证的 Bug 样例。')
			for demo in demos:
				label=demo.name;description={'python_inventory_bug':'Python / 库存结算越界 Bug（pytest 可验证）','python_cart_bug':'Python / 购物车可变默认参数 Bug（pytest 可验证）','python_task_manager':'Python / 命令行任务管理（项目理解）','python_gradebook':'Python / 成绩册（架构、调用与数据流解析）','java_shop':'Java / 分层订单示例（项目理解）','js_notes':'JavaScript / 笔记应用（项目理解）','cpp_calc':'C/C++ / 计算器与测试（项目理解）'}.get(label,label);columns=st.columns([5,1]);columns[0].markdown(f"**{label}**  \n{description}")
				if columns[1].button('导入',key=f"demo-{label}"):
					try:
						with st.spinner(f"正在导入 {label}..."):metadata=project_service.import_local_directory(str(demo),label)
						st.session_state[_E]=metadata[_D];flash(f"演示项目「{label}」导入完成。下一步：到项目探索查看架构、调用和数据流。");st.rerun()
					except Exception as exc:error_block(exc,'导入失败')
if not projects:st.caption('还没有项目。使用上方「导入新项目」开始。')