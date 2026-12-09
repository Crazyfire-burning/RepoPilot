'正则回退提取器。\n\n仅在 Tree-sitter 不可用或未提取到符号时使用，结果会带 ``fallback`` 诊断。\n精度低于 AST，但能保证索引流程不会因环境缺失整体失败。\n'
from __future__ import annotations
_Q='return'
_P=')\\s*\\('
_O='catch'
_N='switch'
_M='while'
_L='for'
_K='relative'
_J='method'
_I='java'
_H='python'
_G='import'
_F='class'
_E='unresolved'
_D='function'
_C='.'
_B=None
_A='{'
import re
from pathlib import PurePosixPath
from repo_pilot.language.base import ExtractionResult,ParsedSource
from repo_pilot.schemas.project import ImportRecord,SymbolRecord
from repo_pilot.utils.hashing import symbol_id
IDENT='[A-Za-z_$][\\w$]*'
def extract(parsed:ParsedSource)->ExtractionResult:
	result=ExtractionResult();language=parsed.language_id;text=parsed.source.decode('utf-8',errors='replace');lines=text.splitlines();rel=parsed.rel_path
	if language==_H:_python(result,lines,rel)
	elif language==_I:_java(result,lines,rel)
	elif language in{'javascript','typescript','tsx'}:_javascript(result,lines,rel,language)
	elif language in{'c','cpp'}:_cpp(result,lines,rel,language)
	return result
def _symbol(language:str,rel:str,name:str,kind:str,start:int,end:int,qualified:str,signature:str)->SymbolRecord:return SymbolRecord(symbol_id=symbol_id(language,rel,qualified,start),name=name,kind=kind,language=language,file_path=rel,start_line=start,end_line=end,qualified_name=qualified,signature=signature.strip()[:240])
def _block_end(lines:list[str],start_index:int,indent:int)->int:
	'Python 风格缩进块结束行（1-based）。';end=start_index+1
	for index in range(start_index+1,len(lines)):
		raw=lines[index]
		if not raw.strip():continue
		current_indent=len(raw)-len(raw.lstrip())
		if current_indent<=indent:break
		end=index+1
	return end
def _python(result:ExtractionResult,lines:list[str],rel:str)->_B:
	A=' as ';stack:list[tuple[int,str,str]]=[];result.symbols.append(_symbol(_H,rel,PurePosixPath(rel).stem,'module',1,max(1,len(lines)),PurePosixPath(rel).stem,f"module {rel}"))
	for(index,line)in enumerate(lines):
		match=re.match('^(?P<indent>\\s*)(?:(?:async)\\s+)?def\\s+(?P<name>\\w+)\\s*\\(',line);kind=_D
		if match is _B:
			match=re.match('^(?P<indent>\\s*)class\\s+(?P<name>\\w+)',line)
			if match is _B:continue
			kind=_F
		indent=len(match.group('indent'))
		while stack and stack[-1][0]>=indent:stack.pop()
		parent=stack[-1][1]if stack else _B
		if kind==_D and stack and stack[-1][2]==_F:kind=_J
		name=match.group('name');qualified=f"{parent}.{name}"if parent else name;end=_block_end(lines,index,indent);signature=line.strip().rstrip(':').rstrip(_A).strip();result.symbols.append(_symbol(_H,rel,name,kind,index+1,end,qualified,signature));stack.append((indent,qualified,_F if kind==_F else _D))
	for(index,line)in enumerate(lines):
		stripped=line.strip();match=re.match('^import\\s+(.+)$',stripped)
		if match:
			for item in match.group(1).split(','):
				module=item.strip().split(A)[0].strip()
				if module:result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=module,names=[module.split(_C)[-1]],kind=_G,line=index+1,resolution=_E,evidence=stripped))
			continue
		match=re.match('^from\\s+([.\\w]+)\\s+import\\s+(.+)$',stripped)
		if match:names=[piece.strip().split(A)[0]for piece in match.group(2).strip('()').split(',')];result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=match.group(1),names=[name for name in names if name],kind=_G,line=index+1,resolution=_K if match.group(1).startswith(_C)else _E,evidence=stripped))
def _java(result:ExtractionResult,lines:list[str],rel:str)->_B:
	package='';type_stack:list[tuple[int,str]]=[];brace_depth=0;pending_type:tuple[int,str]|_B=_B
	for(index,line)in enumerate(lines):
		stripped=line.strip();package_match=re.match('^package\\s+([\\w.]+)\\s*;',stripped)
		if package_match:package=package_match.group(1)
		import_match=re.match('^import\\s+(?:static\\s+)?([\\w.]+(?:\\.\\*)?)\\s*;',stripped)
		if import_match:module=import_match.group(1);result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=module,names=[]if module.endswith('.*')else[module.rsplit(_C,1)[-1]],kind=_G,line=index+1,resolution=_E,evidence=stripped))
		type_match=re.search('\\b(class|interface|enum|record)\\s+('+IDENT+')',stripped)
		if type_match and'('not in stripped[:type_match.start()]:name=type_match.group(2);qualified=_C.join(part for part in[package,*[item[1]for item in type_stack],name]if part);result.symbols.append(_symbol(_I,rel,name,type_match.group(1),index+1,_brace_block_end(lines,index),qualified,stripped.rstrip(_A)));pending_type=brace_depth,name
		if pending_type and _A in stripped:type_stack.append(pending_type);pending_type=_B
		method_match=re.match('^\\s*(?:(?:public|private|protected|static|final|abstract|synchronized|native|default)\\s+)+(?:<[^>]+>\\s*)?[\\w<>\\[\\],.?\\s]+\\s+('+IDENT+_P,line)
		if method_match and method_match.group(1)not in{'if',_L,_M,_N,_O,_Q,'new'}:parent=_C.join(part for part in[package,*[item[1]for item in type_stack]]if part);name=method_match.group(1);result.symbols.append(_symbol(_I,rel,name,_J,index+1,_brace_block_end(lines,index),f"{parent}.{name}"if parent else name,stripped))
		brace_depth+=stripped.count(_A)-stripped.count('}')
		while type_stack and brace_depth<type_stack[-1][0]:type_stack.pop()
def _javascript(result:ExtractionResult,lines:list[str],rel:str,language:str)->_B:
	class_stack:list[str]=[];brace_depth=0;class_depths:list[tuple[int,str]]=[]
	for(index,line)in enumerate(lines):
		stripped=line.strip();class_match=re.match('^(?:export\\s+)?(?:default\\s+)?(?:abstract\\s+)?class\\s+('+IDENT+')',stripped)
		if class_match:name=class_match.group(1);class_stack.append(name);class_depths.append((brace_depth,name));result.symbols.append(_symbol(language,rel,name,_F,index+1,_brace_block_end(lines,index),_C.join(class_stack),stripped.rstrip(_A)))
		function_match=re.match('^(?:export\\s+)?(?:default\\s+)?(?:async\\s+)?function\\s+('+IDENT+_P,stripped)
		if function_match:name=function_match.group(1);result.symbols.append(_symbol(language,rel,name,_D,index+1,_brace_block_end(lines,index),name,stripped.rstrip(_A)))
		arrow_match=re.match('^(?:export\\s+)?(?:const|let|var)\\s+('+IDENT+')\\s*=\\s*(?:async\\s*)?(?:\\([^)]*\\)|'+IDENT+')\\s*=>',stripped)
		if arrow_match:name=arrow_match.group(1);result.symbols.append(_symbol(language,rel,name,_D,index+1,_brace_block_end(lines,index),name,stripped.rstrip(_A)))
		method_match=re.match('^(?:(?:public|private|protected|static|async|get|set)\\s+)*('+IDENT+')\\s*\\([^)]*\\)\\s*\\{',stripped)
		if method_match and class_stack and method_match.group(1)not in{'if',_L,_M,_N,_O,_D}:name=method_match.group(1);qualified=_C.join([*class_stack,name]);result.symbols.append(_symbol(language,rel,name,_J,index+1,_brace_block_end(lines,index),qualified,stripped.rstrip(_A)))
		import_match=re.search('import\\s+.*?from\\s+[\'\\"]([^\'\\"]+)[\'\\"]',stripped)
		if not import_match:import_match=re.search('import\\s+[\'\\"]([^\'\\"]+)[\'\\"]',stripped)
		if import_match:module=import_match.group(1);result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=module,names=[],kind=_G,line=index+1,resolution=_K if module.startswith(_C)else _E,evidence=stripped))
		require_match=re.search('require\\s*\\(\\s*[\'\\"]([^\'\\"]+)[\'\\"]',stripped)
		if require_match:module=require_match.group(1);result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=module,names=[],kind='require',line=index+1,resolution=_K if module.startswith(_C)else _E,evidence=stripped))
		brace_depth+=stripped.count(_A)-stripped.count('}')
		while class_depths and brace_depth<=class_depths[-1][0]:class_depths.pop();class_stack.pop()
def _cpp(result:ExtractionResult,lines:list[str],rel:str,language:str)->_B:
	namespace=''
	for(index,line)in enumerate(lines):
		stripped=line.strip();include_match=re.match('#\\s*include\\s*[<\\"]([^>\\"]+)[>\\"]',stripped)
		if include_match:module=include_match.group(1);result.imports.append(ImportRecord(source_file=rel,raw=stripped,module=module,names=[],kind='include',line=index+1,resolution=_E,evidence=stripped));continue
		namespace_match=re.match('namespace\\s+('+IDENT+')',stripped)
		if namespace_match:namespace=namespace_match.group(1)
		type_match=re.search('\\b(class|struct|enum)\\s+('+IDENT+')',stripped)
		if type_match:name=type_match.group(2);result.symbols.append(_symbol(language,rel,name,type_match.group(1),index+1,_brace_block_end(lines,index),f"{namespace}::{name}"if namespace else name,stripped.rstrip(_A)));continue
		function_match=match_cpp_function(stripped)
		if function_match:name=function_match;result.symbols.append(_symbol(language,rel,name,_D,index+1,_brace_block_end(lines,index),f"{namespace}::{name}"if namespace else name,stripped.rstrip(_A)))
def match_cpp_function(line:str)->str|_B:
	if not line or line.startswith(('#','//','/*','*'))or'='in line.split('(')[0]:return
	if line.endswith(';')and _A not in line:0
	match=re.match('^(?:(?:static|inline|virtual|constexpr|extern|explicit|const|unsigned|signed|long|short|struct|class)\\s+)*(?:[\\w:]+(?:\\s*<[^;{}()]*>)?[\\s*&]+)+('+IDENT+')\\s*\\([^;{}]*\\)\\s*(?:const\\s*)?(?:noexcept\\s*)?\\{?\\s*$',line)
	if not match:return
	name=match.group(1)
	if name in{'if',_L,_M,_N,_O,_Q,'sizeof'}:return
	return name
def _brace_block_end(lines:list[str],start_index:int)->int:
	depth=0;started=False
	for index in range(start_index,len(lines)):
		depth+=lines[index].count(_A)-lines[index].count('}')
		if _A in lines[index]:started=True
		if started and depth<=0:return index+1
	return min(len(lines),start_index+1)