'JavaScript / TypeScript 符号与 import 提取（Tree-sitter）。'
from __future__ import annotations
_H='export_statement'
_G='import'
_F='variable_declaration'
_E='lexical_declaration'
_D='type'
_C='name'
_B='function'
_A=None
import re
from repo_pilot.language.base import ExtractionResult,ParsedSource
from repo_pilot.language.treesitter_adapter import field,make_signature,named_children,node_end_line,node_line,node_text,preceding_comment,strip_comment_markers
from repo_pilot.schemas.project import ImportRecord,SymbolRecord
from repo_pilot.utils.hashing import symbol_id
LANGUAGE_ID='javascript'
_FUNC_VALUES={'arrow_function','function_expression',_B,'generator_function'}
_TYPE_KINDS={'interface_declaration':'interface','type_alias_declaration':_D,'enum_declaration':'enum'}
_IMPORT_RE=re.compile('import\\s+(?P<clause>.*?)\\s*from\\s*[\'\\"](?P<module>[^\'\\"]+)[\'\\"]',re.DOTALL)
_IMPORT_SIDE_EFFECT_RE=re.compile('import\\s*[\'\\"](?P<module>[^\'\\"]+)[\'\\"]')
_EXPORT_FROM_RE=re.compile('export\\s+(?:\\*|\\{[^}]*\\})\\s*from\\s*[\'\\"](?P<module>[^\'\\"]+)[\'\\"]',re.DOTALL)
_REQUIRE_RE=re.compile('require\\s*\\(\\s*[\'\\"](?P<module>[^\'\\"]+)[\'\\"]\\s*\\)')
def extract(parsed:ParsedSource)->ExtractionResult:
	E='require';D='unresolved';C='relative';B='module';A='.';result=ExtractionResult();root=parsed.tree.root_node;source=parsed.source;rel_path=parsed.rel_path
	def add_symbol(node,name:str,kind:str,scope:list[str],*,start_node=_A,signature:str|_A=_A)->_A:qualified=A.join([*scope,name]);start=start_node or node;result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(start)),name=name,kind=kind,language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(start),end_line=node_end_line(node),qualified_name=qualified,parent_symbol=A.join(scope)or _A,signature=signature or make_signature(node,source),docstring=strip_comment_markers(preceding_comment(node,source)),exported=_is_exported(node)))
	def visit(node,scope:list[str],class_stack:list[str])->_A:
		A='constructor';node_type=node.type
		if node_type in{'function_declaration','generator_function_declaration'}:
			name_node=field(node,_C)
			if name_node is not _A:add_symbol(node,node_text(name_node,source),_B,scope)
			return
		if node_type=='class_declaration'or node_type=='abstract_class_declaration':
			name_node=field(node,_C)
			if name_node is not _A:
				name=node_text(name_node,source);add_symbol(node,name,'class',scope);body=field(node,'body')
				for child in named_children(body)if body is not _A else[]:visit(child,[*scope,name],[*class_stack,name])
			return
		if node_type=='method_definition':
			name=_property_name(node,source)
			if name:kind=A if name==A else'method';add_symbol(node,name,kind,scope)
			return
		if node_type in{_E,_F}:
			for declarator in named_children(node):
				if declarator.type!='variable_declarator':continue
				value=field(declarator,'value')
				if value is _A or value.type not in _FUNC_VALUES:continue
				name_node=field(declarator,_C)
				if name_node is _A:continue
				name=node_text(name_node,source);add_symbol(value,name,_B,scope,start_node=declarator)
			return
		if node_type in _TYPE_KINDS:
			name_node=field(node,_C)
			if name_node is not _A:add_symbol(node,node_text(name_node,source),_TYPE_KINDS[node_type],scope)
			return
		for child in named_children(node):visit(child,scope,class_stack)
	visit(root,[],[])
	for node in _walk(root):
		if node.type=='import_statement':
			text=node_text(node,source);match=_IMPORT_RE.search(text)or _IMPORT_SIDE_EFFECT_RE.search(text)
			if not match:continue
			clause=match.groupdict().get('clause')or'';module=match.group(B);result.imports.append(ImportRecord(source_file=rel_path,raw=text,module=module,names=_import_names(clause),kind=_G,line=node_line(node),resolution=C if module.startswith(A)else D,evidence=text.strip().replace('\n',' ')[:300]))
		elif node.type==_H:
			text=node_text(node,source);match=_EXPORT_FROM_RE.search(text)
			if not match:continue
			module=match.group(B);result.imports.append(ImportRecord(source_file=rel_path,raw=text,module=module,names=_import_names(text),kind='export',line=node_line(node),resolution=C if module.startswith(A)else D,evidence=text.strip()[:300]))
		elif node.type=='call_expression':
			text=node_text(node,source);match=_REQUIRE_RE.search(text)
			if not match:continue
			if field(node,_B)is _A:continue
			function_node=field(node,_B)
			if node_text(function_node,source)!=E:continue
			module=match.group(B);result.imports.append(ImportRecord(source_file=rel_path,raw=text,module=module,names=[],kind=E,line=node_line(node),resolution=C if module.startswith(A)else D,evidence=text.strip()[:300]))
	return result
def _property_name(node,source:bytes)->str:
	A='\'"';name_node=field(node,_C)
	if name_node is not _A:return node_text(name_node,source).strip(A)
	for child in named_children(node):
		if child.type in{'property_identifier','private_property_identifier','string'}:return node_text(child,source).strip(A)
	return''
def _is_exported(node)->bool:
	current=node
	while current is not _A and current.parent is not _A:
		parent=current.parent
		if parent.type==_H:return True
		if parent.type in{_E,_F,'declaration'}:current=parent;continue
		break
	return False
def _import_names(clause:str)->list[str]:
	if not clause:return[]
	clause=clause.strip();names:list[str]=[];default_match=re.match('^([A-Za-z_$][\\w$]*)',clause)
	if default_match and default_match.group(1)not in{_D}:names.append(default_match.group(1))
	for piece in re.findall('[A-Za-z_$][\\w$]*',clause):
		if piece in{'as',_D,'from',_G,'default'}:continue
		if piece not in names:names.append(piece)
	return names
def _walk(node):
	stack=[node]
	while stack:current=stack.pop();yield current;stack.extend(reversed([child for child in current.children if child.is_named]))