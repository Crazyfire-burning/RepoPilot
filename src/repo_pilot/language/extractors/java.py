'Java 符号与 import 提取（Tree-sitter）。'
from __future__ import annotations
import re
from repo_pilot.language.base import ExtractionResult,ParsedSource
from repo_pilot.language.treesitter_adapter import field,make_signature,named_children,node_end_line,node_line,node_text,preceding_comment,strip_comment_markers
from repo_pilot.schemas.project import ImportRecord,SymbolRecord
from repo_pilot.utils.hashing import symbol_id
LANGUAGE_ID='java'
_TYPE_KINDS={'class_declaration':'class','interface_declaration':'interface','enum_declaration':'enum','record_declaration':'record','annotation_type_declaration':'annotation'}
def extract(parsed:ParsedSource)->ExtractionResult:
	C='name';B='.';A=None;result=ExtractionResult();root=parsed.tree.root_node;source=parsed.source;rel_path=parsed.rel_path;package=_read_package(root,source)
	def visit(node,class_stack:list[str])->A:
		node_type=node.type
		if node_type in _TYPE_KINDS:
			name_node=field(node,C)
			if name_node is A:return
			name=node_text(name_node,source);qualified=B.join([part for part in[package,*class_stack,name]if part]);result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(node)),name=name,kind=_TYPE_KINDS[node_type],language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(node),end_line=node_end_line(node),qualified_name=qualified,parent_symbol=B.join([part for part in[package,*class_stack]if part])or A,signature=make_signature(node,source),docstring=strip_comment_markers(preceding_comment(node,source,javadoc_only=True))));body=field(node,'body')
			for child in named_children(body)if body is not A else[]:visit(child,[*class_stack,name])
			return
		if node_type=='method_declaration':_add_callable(node,kind='method',class_stack=class_stack);return
		if node_type=='constructor_declaration':_add_callable(node,kind='constructor',class_stack=class_stack);return
		if node_type in{'compact_constructor_declaration','constructor_body'}:return
		for child in named_children(node):visit(child,class_stack)
	def _add_callable(node,*,kind:str,class_stack:list[str])->A:
		name_node=field(node,C)
		if name_node is A:return
		name=node_text(name_node,source);qualified=B.join([part for part in[package,*class_stack,name]if part]);modifiers=' '.join(node_text(child,source)for child in node.children if child.type=='modifiers');result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(node)),name=name,kind=kind,language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(node),end_line=node_end_line(node),qualified_name=qualified,parent_symbol=B.join([part for part in[package,*class_stack]if part])or A,signature=make_signature(node,source),docstring=strip_comment_markers(preceding_comment(node,source,javadoc_only=True)),is_entrypoint=bool(name=='main'and'static'in modifiers and'public'in modifiers)))
	visit(root,[])
	for node in _walk(root):
		if node.type=='import_declaration':
			statement=node_text(node,source).strip();match=re.match('^import\\s+(?:static\\s+)?([\\w.]+(?:\\.\\*)?)\\s*;?$',statement)
			if not match:continue
			module=match.group(1);result.imports.append(ImportRecord(source_file=rel_path,raw=statement,module=module,names=[]if module.endswith('.*')else[module.rsplit(B,1)[-1]],kind='import',line=node_line(node),resolution='unresolved',evidence=statement))
	return result
def _read_package(root,source:bytes)->str:
	for child in named_children(root):
		if child.type=='package_declaration':
			text=node_text(child,source).strip();match=re.match('package\\s+([\\w.]+)\\s*;?',text)
			if match:return match.group(1)
	return''
def _walk(node):
	stack=[node]
	while stack:current=stack.pop();yield current;stack.extend(reversed([child for child in current.children if child.is_named]))