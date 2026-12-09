'根据文件内容与项目配置识别入口候选。'
from __future__ import annotations
_A='main'
import json,re,tomllib
from pathlib import Path
from repo_pilot.schemas.project import EntryPoint,SymbolRecord
_PY_MAIN_RE=re.compile('^if\\s+__name__\\s*==\\s*[\'\\"]__main__[\'\\"]\\s*:',re.MULTILINE)
_JS_ENTRY_NAMES={'index.js','main.js','app.js','server.js','index.ts','main.ts','app.ts','server.ts','src/index.js','src/main.js','src/index.ts','src/main.ts','src/app.js','src/server.js'}
def detect_file_entrypoints(rel_path:str,language:str,text:str,symbols:list[SymbolRecord])->list[EntryPoint]:
	entrypoints:list[EntryPoint]=[]
	if language=='python':
		match=_PY_MAIN_RE.search(text)
		if match:line=text[:match.start()].count('\n')+1;entrypoints.append(EntryPoint(path=rel_path,kind='python_main',name=rel_path,line=line,rule="if __name__ == '__main__'",confidence=.95,description='模块级 __main__ 保护块，脚本可直接执行'))
		if rel_path.endswith('__main__.py'):entrypoints.append(EntryPoint(path=rel_path,kind='python_package_main',name=rel_path,rule='__main__.py（python -m 包入口）',confidence=.8,description='可作为 python -m 包入口'))
	elif language=='java':
		for symbol in symbols:
			if symbol.name==_A and symbol.is_entrypoint:entrypoints.append(EntryPoint(path=rel_path,kind='java_main',name=symbol.qualified_name,line=symbol.start_line,rule='public static void main(String[])',confidence=.95,description='Java 程序入口方法'))
	elif language in{'javascript','typescript','tsx'}:
		lower=rel_path.lower()
		if lower in _JS_ENTRY_NAMES:entrypoints.append(EntryPoint(path=rel_path,kind='js_entry_file',name=rel_path,rule='常见入口文件名',confidence=.6,description='按约定推测的入口文件，需结合 package.json 确认'))
	elif language in{'c','cpp'}:
		for symbol in symbols:
			if symbol.name==_A and symbol.is_entrypoint:entrypoints.append(EntryPoint(path=rel_path,kind='cpp_main',name=symbol.qualified_name,line=symbol.start_line,rule='int main(...)',confidence=.95,description='C/C++ 程序入口函数'))
	return entrypoints
def detect_config_entrypoints(project_root:Path,file_paths:set[str])->list[EntryPoint]:
	'从 package.json / pyproject.toml 等配置中读取声明式入口。';G='CMakeLists.txt';F='build.gradle';E='java_build';D='pom.xml';C='scripts';B='pyproject.toml';A='package.json';root=Path(project_root);entrypoints:list[EntryPoint]=[]
	if A in file_paths:
		try:data=json.loads((root/A).read_text(encoding='utf-8'))
		except(OSError,json.JSONDecodeError):data={}
		if isinstance(data,dict):
			main_field=data.get(_A)
			if isinstance(main_field,str)and main_field:entrypoints.append(EntryPoint(path=A,kind='js_package_main',name=main_field,rule='package.json: main',confidence=.9,description=f"package.json 声明的模块入口：{main_field}"))
			module_field=data.get('module')
			if isinstance(module_field,str)and module_field:entrypoints.append(EntryPoint(path=A,kind='js_package_module',name=module_field,rule='package.json: module',confidence=.8,description=f"package.json 声明的 ESM 入口：{module_field}"))
			scripts=data.get(C)
			if isinstance(scripts,dict):
				for script_name in('start','dev','serve',_A):
					command=scripts.get(script_name)
					if isinstance(command,str)and command:entrypoints.append(EntryPoint(path=A,kind='js_script',name=f"npm run {script_name}",rule=f"package.json: scripts.{script_name}",confidence=.75,description=command[:200]))
	if B in file_paths:
		try:
			with(root/B).open('rb')as handle:data=tomllib.load(handle)
		except(OSError,tomllib.TOMLDecodeError):data={}
		project=data.get('project')if isinstance(data,dict)else None;scripts=project.get(C)if isinstance(project,dict)else None
		if isinstance(scripts,dict):
			for(name,target)in scripts.items():entrypoints.append(EntryPoint(path=B,kind='python_console_script',name=str(name),rule='pyproject.toml: [project.scripts]',confidence=.9,description=str(target)[:200]))
	if D in file_paths:entrypoints.append(EntryPoint(path=D,kind=E,name='maven',rule='存在 pom.xml',confidence=.7,description='Maven 项目，可通过 mvn test / mvn package 构建'))
	if any(path.endswith(F)or path.endswith('build.gradle.kts')for path in file_paths):entrypoints.append(EntryPoint(path=F,kind=E,name='gradle',rule='存在 build.gradle',confidence=.7,description='Gradle 项目，可通过 gradle test 构建'))
	if G in file_paths:entrypoints.append(EntryPoint(path=G,kind='cpp_build',name='cmake',rule='存在 CMakeLists.txt',confidence=.7,description='CMake 项目，可通过 cmake/ctest 构建与测试'))
	return entrypoints