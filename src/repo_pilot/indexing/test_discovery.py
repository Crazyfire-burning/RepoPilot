'测试/静态检查命令发现与登记。\n\nRepoPilot 只执行项目登记过的命令；这里根据项目类型与当前环境给出候选，\n由 ``ProjectService`` 合并进 ``project.json``，执行时只接受 command_id。\n'
from __future__ import annotations
_A=False
import importlib.util,json,shutil,sys
from pathlib import Path
from repo_pilot.config import Settings
from repo_pilot.schemas.repair import ValidationCommand
def _has_module(name:str)->bool:return importlib.util.find_spec(name)is not None
def discover_test_commands(root:Path,settings:Settings)->list[ValidationCommand]:
	N='mvn';M='npm test';L='node_modules';K='npm';J='scripts';I='pytest';H='.repopilot-build';G='--silent';F='compile';E='-m';D='js-npm-test';C='-q';B='auto';A='test';root=Path(root);commands:list[ValidationCommand]=[];files=_relative_files(root);py_files=[path for path in files if path.endswith('.py')]
	if py_files:
		has_tests=any(path.startswith('tests/')or'/tests/'in path or Path(path).name.startswith('test_')or Path(path).name.endswith('_test.py')or Path(path).name=='conftest.py'for path in py_files)
		if has_tests and _has_module(I):commands.append(ValidationCommand(command_id='py-pytest',label='pytest 测试套件',argv=[settings.python_executable,E,I,C],kind=A,timeout=settings.test_timeout,source=B,description='运行项目现有 pytest 测试'))
		elif has_tests:commands.append(ValidationCommand(command_id='py-unittest',label='unittest 测试套件',argv=[settings.python_executable,E,'unittest','discover',C],kind=A,timeout=settings.test_timeout,source=B,description='使用标准库 unittest 发现并运行测试'))
		commands.append(ValidationCommand(command_id='py-compile',label='Python 语法编译检查',argv=[settings.python_executable,E,'compileall',C,'.'],kind=F,timeout=min(settings.test_timeout,90),source=B,description='compileall 检查所有 Python 文件语法（会生成 __pycache__）'))
	package_json=root/'package.json'
	if package_json.exists():
		scripts:dict={}
		try:
			data=json.loads(package_json.read_text(encoding='utf-8'))
			if isinstance(data,dict)and isinstance(data.get(J),dict):scripts=data[J]
		except(OSError,json.JSONDecodeError):scripts={}
		test_script=scripts.get(A);npm=shutil.which(K)
		if isinstance(test_script,str)and test_script and'no test specified'not in test_script.lower():
			if npm and(root/L).exists():commands.append(ValidationCommand(command_id=D,label=M,argv=[npm,A,G],kind=A,timeout=settings.test_timeout,source=B,description=f"package.json 的 test 脚本：{test_script[:120]}"))
			else:commands.append(ValidationCommand(command_id=D,label='npm test（未安装依赖，默认禁用）',argv=[npm or K,A,G],kind=A,timeout=settings.test_timeout,source=B,enabled=_A,description='检测到 test 脚本，但缺少 node_modules；安装依赖后可启用'))
		if npm and(root/L).exists()and not any(command.command_id==D for command in commands):commands.append(ValidationCommand(command_id=D,label=M,argv=[npm,A,G],kind=A,timeout=settings.test_timeout,source=B,enabled=_A,description='未发现 test 脚本，默认跳过'))
	if(root/'pom.xml').exists()and shutil.which(N):commands.append(ValidationCommand(command_id='java-mvn-test',label='Maven 测试',argv=[N,C,A],kind=A,timeout=max(settings.test_timeout,180),source=B,description='运行 Maven 测试（需要本地依赖可用）'))
	if(root/'build.gradle').exists()or(root/'build.gradle.kts').exists():
		gradle=shutil.which('gradle')
		if gradle:commands.append(ValidationCommand(command_id='java-gradle-test',label='Gradle 测试',argv=[gradle,A,C],kind=A,timeout=max(settings.test_timeout,180),source=B,description='运行 Gradle 测试'))
	if(root/'CMakeLists.txt').exists():
		cmake=shutil.which('cmake');ctest=shutil.which('ctest')
		if cmake and ctest:commands.extend([ValidationCommand(command_id='cpp-cmake-configure',label='CMake 配置',argv=[cmake,'-S','.','-B',H,'-DCMAKE_BUILD_TYPE=Debug'],kind=F,timeout=settings.test_timeout,source=B,description='在 .repopilot-build 中生成构建文件'),ValidationCommand(command_id='cpp-cmake-build',label='CMake 构建',argv=[cmake,'--build',H],kind=F,timeout=max(settings.test_timeout,180),source=B,description='构建 C/C++ 项目'),ValidationCommand(command_id='cpp-ctest',label='CTest 测试',argv=[ctest,'--test-dir',H,'--output-on-failure'],kind=A,timeout=settings.test_timeout,source=B,description='运行 CTest 测试')])
	commands.sort(key=lambda command:(0 if command.kind==A else 1,command.command_id));return commands
def merge_validation_commands(existing:list[ValidationCommand],discovered:list[ValidationCommand])->list[ValidationCommand]:
	'保留用户登记项；自动发现项按 command_id 更新。';A='user';merged:dict[str,ValidationCommand]={}
	for command in existing:
		if command.source==A:merged[command.command_id]=command
	for command in discovered:
		if command.command_id in merged:continue
		merged[command.command_id]=command
	for command in existing:
		if command.source!=A and command.command_id not in merged:merged[command.command_id]=command.model_copy(update={'enabled':_A})
	order={command.command_id:index for(index,command)in enumerate(discovered)};return sorted(merged.values(),key=lambda command:(0 if command.source==A else 1,order.get(command.command_id,999)))
def _relative_files(root:Path)->list[str]:
	from repo_pilot.config import get_settings;settings=get_settings();results:list[str]=[]
	for path in root.rglob('*'):
		if not path.is_file()or path.is_symlink():continue
		rel=path.relative_to(root)
		if any(part in settings.ignored_dirs for part in rel.parts[:-1]):continue
		results.append(rel.as_posix())
	return results