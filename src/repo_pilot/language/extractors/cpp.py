'C / C++ 符号与 include 提取（Tree-sitter）。'
from __future__ import annotations
_D='function_declarator'
_C='name'
_B='declarator'
_A=None
import re
from repo_pilot.language.base import ExtractionResult,ParsedSource
from repo_pilot.language.treesitter_adapter import field,make_signature,named_children,node_end_line,node_line,node_text,preceding_comment,strip_comment_markers
from repo_pilot.schemas.project import ImportRecord,SymbolRecord
from repo_pilot.utils.hashing import symbol_id
LANGUAGE_ID='cpp'
_TYPE_KINDS={'class_specifier':'class','struct_specifier':'struct','union_specifier':'union','enum_specifier':'enum'}
def extract(parsed:ParsedSource)->ExtractionResult:
	result=ExtractionResult();root=parsed.tree.root_node;source=parsed.source;rel_path=parsed.rel_path;has_cpp_features=parsed.language_id=='cpp'and _looks_like_cpp(source)
	def add_symbol(node,name:str,kind:str,scope:list[str],**kwargs)->_A:qualified='::'.join([*scope,name]);start_node=kwargs.pop('start_node',node);result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(start_node)),name=name,kind=kind,language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(start_node),end_line=node_end_line(node),qualified_name=qualified,parent_symbol='::'.join(scope)or _A,signature=kwargs.pop('signature',_A)or make_signature(node,source),docstring=strip_comment_markers(preceding_comment(node,source)),**kwargs))
	def visit(node,scope:list[str],class_stack:list[str])->_A:
		A='body';node_type=node.type
		if node_type=='namespace_definition':
			name_node=field(node,_C);name=node_text(name_node,source)if name_node is not _A else'';body=field(node,A)
			for child in named_children(body)if body is not _A else[]:visit(child,[*scope,name]if name else scope,class_stack)
			return
		if node_type in _TYPE_KINDS:
			name_node=field(node,_C)
			if name_node is _A:return
			name=node_text(name_node,source);add_symbol(node,name,_TYPE_KINDS[node_type],scope);body=field(node,A)
			for child in named_children(body)if body is not _A else[]:visit(child,[*scope,name],[*class_stack,name])
			return
		if node_type=='function_definition':
			name=_declarator_name(field(node,_B),source)
			if name:kind='method'if class_stack else'function';modifiers=node_text(node,source)[:200];add_symbol(node,name,kind,scope,is_entrypoint=bool(name=='main'and re.search('\\bmain\\s*\\(',modifiers)))
			return
		if node_type=='declaration':
			declarator=field(node,_B);name=_declarator_name(declarator,source)if declarator is not _A else''
			if name and _is_function_declarator(declarator):add_symbol(node,name,'function_declaration',scope)
			return
		for child in named_children(node):visit(child,scope,class_stack)
	visit(root,[],[])
	if not has_cpp_features:
		for symbol in result.symbols:symbol.language='c'
	for node in _walk(root):
		if node.type!='preproc_include':continue
		text=node_text(node,source).strip();path_node=field(node,'path')
		if path_node is not _A:raw_path=node_text(path_node,source).strip()
		else:match=re.search('[<"]([^>"]+)[>"]',text);raw_path=match.group(1)if match else''
		module=raw_path.strip('<>"');result.imports.append(ImportRecord(source_file=rel_path,raw=text,module=module,names=[],kind='include',line=node_line(node),resolution='unresolved',evidence=text))
	return result
def _looks_like_cpp(source:bytes)->bool:head=source[:20000].decode('utf-8',errors='replace');return bool(re.search('\\b(class|namespace|template|using\\s+namespace|std::)\\b',head))
def _declarator_name(declarator,source:bytes)->str:
	'从声明符中取出函数名。';A='qualified_identifier'
	if declarator is _A:return''
	node_type=declarator.type
	if node_type in{'identifier','field_identifier','type_identifier'}:return node_text(declarator,source)
	if node_type=='destructor_name':return'~'+node_text(declarator,source).lstrip('~')
	if node_type in{'operator_name',A}:
		text=node_text(declarator,source)
		if node_type==A:name_node=field(declarator,_C);return node_text(name_node,source)if name_node is not _A else text.split('::')[-1]
		return text
	if node_type==_D:inner=field(declarator,_B);return _declarator_name(inner,source)
	if node_type in{'pointer_declarator','reference_declarator','parenthesized_declarator'}:
		inner=field(declarator,_B)
		if inner is _A:
			for child in named_children(declarator):
				if child.type.endswith(_B):inner=child;break
		return _declarator_name(inner,source)
	for child in named_children(declarator):
		if _B in child.type:
			found=_declarator_name(child,source)
			if found:return found
	return''
def _is_function_declarator(declarator)->bool:return declarator is not _A and _D in _descendant_types(declarator,limit=4)
def _descendant_types(node,*,limit:int=4)->set[str]:
	types={node.type};frontier=[node]
	for _ in range(limit):
		next_frontier=[]
		for item in frontier:
			for child in named_children(item):types.add(child.type);next_frontier.append(child)
		frontier=next_frontier
	return types
def _walk(node):
	stack=[node]
	while stack:current=stack.pop();yield current;stack.extend(reversed([child for child in current.children if child.is_named]))