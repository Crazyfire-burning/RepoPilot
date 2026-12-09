'RepoPilot 命令行入口（无 Streamlit 的完整闭环，便于演示与自动化测试）。'
from __future__ import annotations
_X='bug_fix'
_W='understand'
_V='symbol_count'
_U='index_status'
_T='task_type'
_S='status'
_R='settings'
_Q='none'
_P='awaiting_approval'
_O='summary'
_N='final_report'
_M='path'
_L='state'
_K='report'
_J='file_count'
_I=None
_H=False
_G='error'
_F='run_id'
_E='name'
_D='manager'
_C='project_id'
_B='task'
_A='project'
import argparse,json,sys
from pathlib import Path
from typing import Any
from repo_pilot.config import APP_ROOT,get_settings
from repo_pilot.mcp.client import mcp_selftest
from repo_pilot.services.project_service import ProjectService
from repo_pilot.services.report_service import ReportService
from repo_pilot.services.task_service import TaskService,TaskServiceError
from repo_pilot.workspace.manager import WorkspaceManager
def _services():settings=get_settings();manager=WorkspaceManager(settings);return{_R:settings,_D:manager,_A:ProjectService(settings,manager),_B:TaskService(settings,manager),_K:ReportService(settings,manager)}
def _resolve_project(services,value:str)->str:
	projects=services[_A].list_projects()
	for project in projects:
		if project[_C]==value:return project[_C]
	matches=[project for project in projects if project[_E]==value]
	if len(matches)==1:return matches[0][_C]
	matches=[project for project in projects if value.lower()in project[_E].lower()]
	if len(matches)==1:return matches[0][_C]
	raise SystemExit(f"无法唯一确定项目：{value!r}。现有项目：{", ".join(p[_E]for p in projects)or"无"}")
def _print_run_result(result:dict[str,Any],*,verbose:bool=_H,manager=_I)->_I:
	A='progress';task=result.get(_B)or{};state=result.get(_L)or{};print(f"运行 ID：{task.get(_F)}");print(f"状态：{task.get(_S)}");print(f"任务类型：{task.get(_T)}")
	if result.get(A):print(f"执行节点：{" -> ".join(result[A])}")
	if result.get(_G):print(f"错误：{result[_G]}")
	plan=state.get('repair_plan')
	if plan:
		print(f"\nPatch：{plan.get("plan_id")}  目标文件：{", ".join(c[_M]for c in plan.get("changes")or[])}");print('风险：')
		for risk in plan.get('risks')or[]:print(f"  - {risk}")
		print('测试计划：')
		for item in plan.get('test_plan')or[]:print(f"  - {item}")
		if verbose:print('\n--- Patch Diff ---');print(plan.get('diff',''))
	report=state.get(_N)
	if report:print(f"\n结论：{report.get(_O)}")
	if manager and task.get(_F):
		try:run_dir=manager.get_run_dir(task[_C],task[_F]);print(f"运行目录：{run_dir}")
		except Exception:0
def _read_request(parts:list[str])->str:return' '.join(parts).strip()
def cmd_import(args,services)->int:
	metadata=services[_A].import_local_directory(args.path,args.name);print(f"项目已导入：{metadata[_E]} ({metadata[_C]})");print(f"文件：{metadata.get(_J)}，索引状态：{metadata.get(_U)}")
	for warning in(metadata.get('warnings')or[])[:5]:print(f"警告：{warning}")
	return 0
def cmd_projects(args,services)->int:
	projects=services[_A].list_projects()
	if not projects:print('还没有项目。');return 0
	for project in projects:print(f"{project[_C]}  {project[_E]}  files={project.get(_J,0)}  index={project.get(_U)}")
	return 0
def cmd_index(args,services)->int:project_id=_resolve_project(services,args.project);manifest=services[_A].reindex(project_id);print(f"索引完成：文件 {manifest[_J]}，符号 {manifest[_V]}，导入 {manifest["import_count"]}，诊断 {manifest["diagnostic_count"]}");return 0
def cmd_summary(args,services)->int:
	B='test_commands';A='entrypoints';project_id=_resolve_project(services,args.project);summary=services[_A].get_summary(project_id)
	if args.json:print(json.dumps(summary,ensure_ascii=_H,indent=2));return 0
	print(f"项目：{summary[_E]}（{summary[_C]}）");print(f"文件：{summary[_J]}，代码文件：{summary["code_file_count"]}，符号：{summary[_V]}");print(f"语言：{summary["languages"]}");print(f"入口候选：{len(summary.get(A)or[])}")
	for entry in(summary.get(A)or[])[:8]:print(f"  - {entry[_M]}:{entry.get("line")or""} {entry[_E]}（{entry["rule"]}）")
	print(f"测试命令：{len(summary.get(B)or[])}")
	for command in summary.get(B)or[]:print(f"  - [{command["command_id"]}] {" ".join(command["argv"])}")
	return 0
def cmd_understand(args,services)->int:
	A='answer';project_id=_resolve_project(services,args.project);request=_read_request(args.request);result=services[_B].start_run(project_id,request,_W,use_mcp=args.mcp);_print_run_result(result,verbose=args.verbose,manager=services[_D]);state=result.get(_L)or{}
	if args.json:print(json.dumps(state.get(_N)or{},ensure_ascii=_H,indent=2))
	elif state.get(A):print('\n'+state[A])
	return 0 if not result.get(_G)else 1
def cmd_bug(args,services)->int:
	project_id=_resolve_project(services,args.project);request=_read_request(args.request);task_service=services[_B];result=task_service.start_run(project_id,request,_X,use_mcp=args.mcp);_print_run_result(result,verbose=args.verbose,manager=services[_D])
	if result.get(_P)and args.decision!=_Q:print(f"\n自动审批：{args.decision}");result=task_service.resume_run(project_id,result[_B][_F],args.decision,args.comment);_print_run_result(result,verbose=args.verbose,manager=services[_D])
	if result.get(_P):print('\nPatch 正在等待审批。运行 `repopilot resume <project> <run_id> approve` 继续。')
	return 0 if not result.get(_G)else 1
def cmd_resume(args,services)->int:project_id=_resolve_project(services,args.project);result=services[_B].resume_run(project_id,args.run_id,args.decision,args.comment);_print_run_result(result,verbose=args.verbose,manager=services[_D]);return 0 if not result.get(_G)else 1
def cmd_runs(args,services)->int:
	if args.project:project_id=_resolve_project(services,args.project);runs=services[_K].list_runs(project_id)
	else:runs=services[_K].list_all_runs()
	if args.json:print(json.dumps(runs,ensure_ascii=_H,indent=2));return 0
	for run in runs:print(f"{run[_F]}  {run.get("created_at")}  {run.get(_T)}  {run.get(_S)}  {(run.get("user_request")or"")[:60]}")
	return 0
def cmd_mcp_test(args,services)->int:
	B='tools';A='ok';project_id=_resolve_project(services,args.project);result=mcp_selftest(project_id,services[_R]);print(f"MCP 自检：{"成功"if result[A]else"存在失败项"}");print(f"发现工具 {len(result[B])} 个：")
	for tool in result[B]:print(f"  - {tool[_E]}: {(tool.get("description")or"")[:80]}")
	for call in result['calls']:print(f"调用 {call["tool"]}: {"成功"if call[A]else"失败"}")
	return 0 if result[A]else 1
def cmd_demo(args,services)->int:
	demo_path=APP_ROOT/'demo_projects'/'python_inventory_bug'
	if not demo_path.exists():print(f"演示项目不存在：{demo_path}");return 1
	metadata=services[_A].import_local_directory(str(demo_path),'演示-库存结算Bug');project_id=metadata[_C];print(f"已导入演示项目：{project_id}");request='库存结算出现 IndexError：calculate_total 计算总价值时多遍历了一次，请定位原因并修复。';task_service=services[_B];result=task_service.start_run(project_id,request,_X);_print_run_result(result,verbose=args.verbose,manager=services[_D])
	if result.get(_P):print(f"\n用户审批：{args.decision}");result=task_service.resume_run(project_id,result[_B][_F],args.decision,'演示自动审批');_print_run_result(result,verbose=args.verbose,manager=services[_D])
	report=(result.get(_L)or{}).get(_N)or{}
	if report:print(f"\n最终结论：{report.get(_O)}");run_dir=services[_D].get_run_dir(project_id,result[_B][_F]);print(f"报告文件：{run_dir/"final_report.md"}")
	return 0
def build_parser()->argparse.ArgumentParser:I='--comment';H='revise';G='--decision';F='--mcp';E='request';D='reject';C='approve';B='--verbose';A='store_true';parser=argparse.ArgumentParser(prog='repopilot',description='RepoPilot 命令行');parser.add_argument('--json',action=A,help='以 JSON 输出（部分命令）');sub=parser.add_subparsers(dest='command',required=True);p=sub.add_parser('import',help='导入本机项目');p.add_argument(_M);p.add_argument('--name');p.set_defaults(func=cmd_import);p=sub.add_parser('projects',help='列出项目');p.set_defaults(func=cmd_projects);p=sub.add_parser('index',help='重建项目索引');p.add_argument(_A);p.set_defaults(func=cmd_index);p=sub.add_parser(_O,help='查看项目摘要');p.add_argument(_A);p.set_defaults(func=cmd_summary);p=sub.add_parser(_W,help='执行项目理解任务');p.add_argument(_A);p.add_argument(E,nargs='+');p.add_argument(F,action=A,help='通过 MCP Server 提供工具');p.add_argument(B,action=A);p.set_defaults(func=cmd_understand);p=sub.add_parser('bug',help='执行 Bug 修复任务');p.add_argument(_A);p.add_argument(E,nargs='+');p.add_argument(G,choices=[_Q,C,D,H],default=_Q);p.add_argument(I);p.add_argument(F,action=A);p.add_argument(B,action=A);p.set_defaults(func=cmd_bug);p=sub.add_parser('resume',help='继续等待审批的运行');p.add_argument(_A);p.add_argument(_F);p.add_argument('decision',choices=[C,D,H]);p.add_argument(I);p.add_argument(B,action=A);p.set_defaults(func=cmd_resume);p=sub.add_parser('runs',help='列出运行记录');p.add_argument(_A,nargs='?');p.set_defaults(func=cmd_runs);p=sub.add_parser('mcp-test',help='运行 MCP 工具发现与调用自检');p.add_argument(_A);p.set_defaults(func=cmd_mcp_test);p=sub.add_parser('demo',help='导入内置 Bug 演示项目并跑完整闭环');p.add_argument(G,choices=[C,D],default=C);p.add_argument(B,action=A);p.set_defaults(func=cmd_demo);return parser
def main(argv:list[str]|_I=_I)->int:
	B='replace';A='utf-8'
	try:sys.stdout.reconfigure(encoding=A,errors=B);sys.stderr.reconfigure(encoding=A,errors=B)
	except Exception:0
	parser=build_parser();args=parser.parse_args(argv);services=_services()
	try:return int(args.func(args,services)or 0)
	except TaskServiceError as exc:print(f"任务失败：{exc}");return 1
	except KeyboardInterrupt:print('已中断。');return 130
if __name__=='__main__':raise SystemExit(main())