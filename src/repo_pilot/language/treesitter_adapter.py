'Tree-sitter 适配与通用 AST 工具。'
from __future__ import annotations
_E='replace'
_D='tree_sitter_typescript'
_C=False
_B='language'
_A=None
import re
from functools import lru_cache
from typing import Any,Iterator
from repo_pilot.language.base import BaseLanguageAdapter,ExtractionResult,ParsedSource
from repo_pilot.schemas.project import DiagnosticRecord,ImportRecord,SymbolRecord
from repo_pilot.utils.logging import get_logger
logger=get_logger('language.treesitter')
_LANGUAGE_PACK_ERROR:str|_A=_A
_GRAMMAR_MODULES:dict[str,tuple[str,str]]={'python':('tree_sitter_python',_B),'java':('tree_sitter_java',_B),'javascript':('tree_sitter_javascript',_B),'typescript':(_D,'language_typescript'),'tsx':(_D,'language_tsx'),'c':('tree_sitter_c',_B),'cpp':('tree_sitter_cpp',_B)}
def language_pack_available()->bool:
	try:import tree_sitter_language_pack;return True
	except Exception:return _C
def _individual_parser(grammar:str):
	'从分语言包加载 Parser，兼容 py-tree-sitter 0.21~0.25 的 API。';mapping=_GRAMMAR_MODULES.get(grammar)
	if mapping is _A:return _A,f"没有 {grammar} 的 grammar 配置"
	module_name,function_name=mapping
	try:
		import importlib,tree_sitter as ts;module=importlib.import_module(module_name);loader=getattr(module,function_name,_A)or getattr(module,_B,_A)
		if loader is _A:return _A,f"{module_name} 未导出 language()"
		capsule=loader()
		try:language=ts.Language(capsule)
		except TypeError:language=capsule
		try:parser=ts.Parser(language)
		except TypeError:parser=ts.Parser();parser.set_language(language)
		return parser,_A
	except Exception as exc:return _A,f"{module_name}: {type(exc).__name__}: {exc}"
@lru_cache(maxsize=16)
def get_ts_language(language_id:str):
	'加载 tree-sitter 语法。失败时返回 (None, 原因)。';parser,error=get_ts_parser(language_id)
	if parser is _A:return _A,error
	return getattr(parser,_B,_A),_A
@lru_cache(maxsize=16)
def get_ts_parser(language_id:str):
	try:from tree_sitter_language_pack import get_parser;return get_parser(language_id),_A
	except Exception:0
	return _individual_parser(language_id)
def node_text(node:Any,source:bytes)->str:
	try:return source[node.start_byte:node.end_byte].decode('utf-8',errors=_E)
	except Exception:return''
def node_line(node:Any)->int:return int(node.start_point[0])+1
def node_end_line(node:Any)->int:return int(node.end_point[0])+1
def named_children(node:Any)->list[Any]:return[child for child in node.children if child.is_named]
def walk(node:Any)->Iterator[Any]:
	stack=[node]
	while stack:current=stack.pop();yield current;stack.extend(reversed([child for child in current.children if child.is_named]))
def field(node:Any,name:str)->Any|_A:
	try:return node.child_by_field_name(name)
	except Exception:return
def collapse_whitespace(text:str)->str:return re.sub('\\s+',' ',text).strip()
def make_signature(node:Any,source:bytes,*,limit:int=240)->str:
	body=field(node,'body');end=body.start_byte if body is not _A else node.end_byte;raw=source[node.start_byte:end].decode('utf-8',errors=_E).strip();signature=collapse_whitespace(raw)
	if signature.endswith('{'):signature=signature[:-1].rstrip()
	if signature.endswith(':'):signature=signature[:-1].rstrip()
	if len(signature)>limit:signature=signature[:limit]+' …'
	return signature or node_text(node,source)[:limit]
def first_error_line(root:Any)->tuple[int|_A,int]:
	count=0;line:int|_A=_A;stack=[root]
	while stack:
		node=stack.pop()
		if node.type=='ERROR'or getattr(node,'is_missing',_C):
			count+=1
			if line is _A:line=node_line(node)
		stack.extend(node.children)
	return line,count
def preceding_comment(node:Any,source:bytes,*,javadoc_only:bool=_C)->str|_A:
	parent=node.parent
	if parent is _A:return
	siblings=[child for child in parent.children if child.is_named]
	try:index=siblings.index(node)
	except ValueError:return
	for candidate in reversed(siblings[:index]):
		if candidate.type in{'comment','block_comment','line_comment'}:
			text=node_text(candidate,source).strip()
			if javadoc_only and not text.startswith('/**'):return
			return text
		break
def strip_comment_markers(text:str|_A)->str|_A:
	if not text:return
	cleaned=text.strip();cleaned=re.sub('^/\\*+|\\*+/$','',cleaned);cleaned=re.sub('^//+','',cleaned);cleaned=re.sub('^\\*','',cleaned,flags=re.MULTILINE);cleaned='\n'.join(line.strip()for line in cleaned.splitlines()).strip();return cleaned or _A
def python_docstring(node:Any,source:bytes)->str|_A:
	body=field(node,'body')
	if body is _A:return
	for child in body.children:
		if not child.is_named:continue
		if child.type=='expression_statement'and child.children:
			first=child.children[0]
			if first.type in{'string','concatenated_string'}:raw=node_text(first,source);return strip_python_string(raw)
		return
def strip_python_string(raw:str)->str|_A:text=raw.strip();text=re.sub('^[rRuUbBfF]{0,2}(\'\'\'|\\"\\"\\"|\'|\\")','',text);text=re.sub('(\'\'\'|\\"\\"\\"|\'|\\")$','',text);lines=[line.strip()for line in text.splitlines()];cleaned='\n'.join(lines).strip();return cleaned or _A
class TreeSitterLanguageAdapter(BaseLanguageAdapter):
	'Tree-sitter 解析 + 语言专属提取器；失败时回退到正则提取。'
	def __init__(self,language_id:str,display_name:str,extensions:set[str],extractor_module:str)->_A:self.language_id=language_id;self.display_name=display_name;self.extensions=extensions;self.extractor_module=extractor_module
	def parse(self,rel_path:str,source:bytes)->ParsedSource:
		parsed=ParsedSource(language_id=self.language_id,source=source,rel_path=rel_path);parser,error=get_ts_parser(self.language_id)
		if parser is _A:parsed.load_error=error or'tree-sitter 解析器不可用';parsed.used_fallback=True;return parsed
		try:
			tree=parser.parse(source);parsed.tree=tree;line,count=first_error_line(tree.root_node);parsed.parse_errors=count
			if count:parsed.diagnostics.append(DiagnosticRecord(path=rel_path,severity='warning',message=f"语法树包含 {count} 处错误节点，符号提取可能不完整",line=line,source='tree-sitter'))
		except Exception as exc:parsed.load_error=f"解析失败：{exc}";parsed.used_fallback=True
		return parsed
	def extract(self,parsed:ParsedSource)->ExtractionResult:
		result=ExtractionResult(diagnostics=list(parsed.diagnostics));module=_A
		if parsed.tree is not _A:
			try:module=__import__(self.extractor_module,fromlist=['extract']);extracted=module.extract(parsed);result.symbols=extracted.symbols;result.imports=extracted.imports;result.diagnostics.extend(extracted.diagnostics)
			except Exception as exc:logger.exception('提取器异常：%s',self.language_id);result.diagnostics.append(DiagnosticRecord(path=parsed.rel_path,severity='error',message=f"符号提取失败：{type(exc).__name__}: {exc}",source='extractor'))
		if parsed.tree is _A or not result.symbols and not result.imports and parsed.source.strip():
			from repo_pilot.language.extractors import regex_fallback;fallback=regex_fallback.extract(parsed)
			if fallback.symbols:result.symbols=fallback.symbols;result.imports=fallback.imports;result.diagnostics.append(DiagnosticRecord(path=parsed.rel_path,severity='info',message='Tree-sitter 不可用或未提取到符号，已使用正则回退（精度有限）',source='fallback'))
		return result
	def extract_symbols(self,parsed:ParsedSource)->list[SymbolRecord]:return self.extract(parsed).symbols
	def extract_imports(self,parsed:ParsedSource)->list[ImportRecord]:return self.extract(parsed).imports