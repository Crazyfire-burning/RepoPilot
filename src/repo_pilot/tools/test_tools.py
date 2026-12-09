'受控测试执行器。\n\n- 只执行项目登记过的命令（command_id），不接受任意 shell 字符串；\n- 参数数组启动进程，不经过 shell；\n- 限制工作目录、超时与环境变量；\n- 截断输出并返回结构化结果。\n'
from __future__ import annotations
_J='description'
_I='passed'
_H='timeout'
_G=False
_F='error'
_E='failed'
_D='type'
_C='utf-8'
_B=True
_A=None
import os,shutil,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from repo_pilot.schemas.repair import CommandResult,ValidationCommand
from repo_pilot.tools.registry import ToolContext,ToolSpec,fail,ok
from repo_pilot.utils.paths import PathSecurityError,normalize_rel_path,safe_join
_MAX_TIMEOUT=600
_CREATE_NO_WINDOW=134217728 if os.name=='nt'else 0
class CommandRejected(Exception):0
def run_tests(context:ToolContext,command_ids:list[str]|_A=_A,timeout_seconds:int|_A=_A,**_:Any)->dict[str,Any]:
	commands=[command for command in context.bundle.test_commands if command.enabled]
	if command_ids:
		wanted={str(item)for item in command_ids};commands=[command for command in commands if command.command_id in wanted];missing=wanted-{command.command_id for command in commands}
		if missing:return fail(context,f"未登记或已禁用命令：{", ".join(sorted(missing))}",code='unknown_command')
	if not commands:return ok(context,status='skipped',results=[],summary='项目没有可执行的测试/检查命令（可能缺少测试配置或运行环境）。',note='可在项目管理页登记允许执行的测试命令。')
	results:list[CommandResult]=[]
	for command in commands:
		result=execute_command(context.working.root,command,context.settings,timeout_override=timeout_seconds);results.append(result)
		if context.run_dir:_append_result(context,result)
	failed=[result for result in results if result.status in{_E,_H,_F}];status=_E if failed else _I;summary=f"{len(results)} 个命令，{len(results)-len(failed)} 个通过，{len(failed)} 个失败"if failed else f"{len(results)} 个命令全部通过";return ok(context,status=status,results=[result.model_dump(mode='json')for result in results],summary=summary,command_count=len(results))
def execute_command(working_root:Path,command:ValidationCommand,settings,*,timeout_override:int|_A=_A)->CommandResult:
	started_at=datetime.now(timezone.utc).isoformat(timespec='seconds');timeout=int(timeout_override or command.timeout or settings.test_timeout);timeout=max(1,min(timeout,_MAX_TIMEOUT));argv=list(command.argv)
	try:_validate_command(argv,settings);cwd=_resolve_cwd(working_root,command.cwd)
	except CommandRejected as exc:return CommandResult(command_id=command.command_id,label=command.label,argv=argv,cwd=command.cwd,status=_F,error=str(exc),started_at=started_at)
	env=_build_env(settings);started=time.perf_counter()
	try:process=subprocess.Popen(argv,cwd=str(cwd),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=_CREATE_NO_WINDOW)
	except(OSError,ValueError)as exc:return CommandResult(command_id=command.command_id,label=command.label,argv=argv,cwd=command.cwd,status=_F,error=f"启动进程失败：{exc}",duration_ms=int((time.perf_counter()-started)*1000),started_at=started_at)
	timed_out=_G
	try:stdout,stderr=process.communicate(timeout=timeout)
	except subprocess.TimeoutExpired:
		timed_out=_B;_terminate_tree(process)
		try:stdout,stderr=process.communicate(timeout=10)
		except subprocess.TimeoutExpired:stdout,stderr=b'',b''
	duration_ms=int((time.perf_counter()-started)*1000);stdout_text=_truncate(_decode(stdout),settings.test_output_limit);stderr_text=_truncate(_decode(stderr),settings.test_output_limit)
	if timed_out:status=_H;error=f"命令超过 {timeout} 秒，已终止"
	elif process.returncode==0:status=_I;error=_A
	else:status=_E;error=f"退出码 {process.returncode}"
	return CommandResult(command_id=command.command_id,label=command.label,argv=argv,cwd=command.cwd,exit_code=process.returncode,duration_ms=duration_ms,status=status,stdout_tail=stdout_text,stderr_tail=stderr_text,started_at=started_at,error=error)
def _validate_command(argv:list[str],settings)->_A:
	if not argv or not all(isinstance(item,str)and item for item in argv):raise CommandRejected('命令为空或包含非法参数')
	executable=argv[0];resolved=shutil.which(executable)if not Path(executable).is_absolute()else executable
	if not resolved:raise CommandRejected(f"可执行文件不在 PATH 中：{executable}")
	stem=Path(resolved).name.lower()
	if stem.endswith('.exe'):stem=stem[:-4]
	if stem not in settings.allowed_executables:raise CommandRejected(f"可执行文件不在白名单：{executable}（允许：{", ".join(sorted(settings.allowed_executables))}）")
	for item in argv:
		if'\x00'in item:raise CommandRejected('参数包含非法字符')
def _resolve_cwd(working_root:Path,cwd:str)->Path:
	rel=normalize_rel_path(cwd or'.',allow_empty=_B)
	if not rel:path=Path(working_root).resolve()
	else:path=safe_join(working_root,rel,must_exist=_B)
	if not path.is_dir():raise CommandRejected(f"工作目录不存在：{cwd}")
	return path
def _build_env(settings)->dict[str,str]:
	D='TMP';C='TEMP';B='PATH';A='1';env:dict[str,str]={}
	for key in settings.env_allowlist:
		if key in{'PYTHONPATH','PYTHONHOME'}:continue
		value=os.environ.get(key)
		if value:env[key]=value
	env.setdefault(B,os.environ.get(B,''));env['PYTHONIOENCODING']=_C;env['PYTHONUTF8']=A;env['PYTHONUNBUFFERED']=A;env['NO_COLOR']=A;env['TERM']='dumb';env.setdefault(C,os.environ.get(C,'.'));env.setdefault(D,os.environ.get(D,'.'));return env
def _terminate_tree(process:subprocess.Popen)->_A:
	if os.name=='nt':
		try:subprocess.run(['taskkill','/F','/T','/PID',str(process.pid)],capture_output=_B,timeout=10,creationflags=_CREATE_NO_WINDOW);return
		except Exception:0
	try:process.kill()
	except OSError:0
def _decode(data:bytes|_A)->str:
	if not data:return''
	for encoding in(_C,'gbk','latin-1'):
		try:return data.decode(encoding)
		except UnicodeDecodeError:continue
	return data.decode(_C,errors='replace')
def _truncate(text:str,limit:int)->str:
	if len(text)<=limit:return text
	return f"…（输出已截断，保留最后 {limit} 字符）\n"+text[-limit:]
def _append_result(context:ToolContext,result:CommandResult)->_A:
	import json;path=Path(context.run_dir)/'test_commands.jsonl'
	try:
		with path.open('a',encoding=_C)as handle:handle.write(json.dumps(result.model_dump(mode='json'),ensure_ascii=_G)+'\n')
	except OSError:0
TOOLS:list[ToolSpec]=[ToolSpec(name='run_tests',description='执行项目登记过的测试/静态检查命令，返回每个命令的退出码与输出尾部。',parameters={_D:'object','properties':{'command_ids':{_D:'array','items':{_D:'string'},_J:'选择性执行已登记的命令 ID；省略表示全部启用命令'},'timeout_seconds':{_D:'integer',_J:'本次执行的超时时间（秒）'}},'additionalProperties':_G},handler=run_tests,permission='execute')]