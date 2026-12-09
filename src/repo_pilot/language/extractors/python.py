'Python 符号与 import 提取（Tree-sitter）。'
from __future__ import annotations
_A='.'
import re
from repo_pilot.language.base import ExtractionResult,ParsedSource
from repo_pilot.language.treesitter_adapter import field,make_signature,named_children,node_end_line,node_line,node_text,python_docstring
from repo_pilot.schemas.project import ImportRecord,SymbolRecord
from repo_pilot.utils.hashing import symbol_id
LANGUAGE_ID='python'
_IMPORT_ITEM_RE=re.compile('^(?P<module>[A-Za-z_][\\w.]*)(?:\\s+as\\s+(?P<alias>\\w+))?$')
_FROM_RE=re.compile('^from\\s+(?P<module>[.\\w]+)\\s+import\\s+(?P<names>.+)$',re.DOTALL)
def extract(parsed:ParsedSource)->ExtractionResult:
	E='unresolved';D='relative';C='import';B='module';A=None;result=ExtractionResult();root=parsed.tree.root_node;source=parsed.source;rel_path=parsed.rel_path;module_name=_module_name(rel_path);result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,module_name,1),name=module_name.rsplit(_A,1)[-1]or module_name,kind=B,language=LANGUAGE_ID,file_path=rel_path,start_line=1,end_line=max(1,len(source.splitlines())),qualified_name=module_name,signature=f"module {module_name}",docstring=python_docstring(root,source)))
	def visit(node,class_stack:list[str],function_stack:list[str])->A:
		E='body';D='name';C='function_definition';B='class_definition';node_type=node.type
		if node_type=='decorated_definition':
			for child in named_children(node):
				if child.type in{B,C}:visit(child,class_stack,function_stack);break
			return
		if node_type==B:
			name_node=field(node,D)
			if name_node is A:return
			name=node_text(name_node,source);qualified=_A.join([*class_stack,name]);result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(node)),name=name,kind='class',language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(node),end_line=node_end_line(node),qualified_name=qualified,parent_symbol=_A.join(class_stack)or A,signature=make_signature(node,source),docstring=python_docstring(node,source)));body=field(node,E)
			for child in named_children(body)if body is not A else[]:visit(child,[*class_stack,name],function_stack)
			return
		if node_type in{C,'async_function_definition'}:
			name_node=field(node,D)
			if name_node is A:return
			name=node_text(name_node,source);kind='method'if class_stack else'function';qualified=_A.join([*class_stack,*function_stack[-1:],name])if function_stack else _A.join([*class_stack,name]);parent=_A.join([*class_stack,*function_stack])or A;result.symbols.append(SymbolRecord(symbol_id=symbol_id(LANGUAGE_ID,rel_path,qualified,node_line(node)),name=name,kind=kind,language=LANGUAGE_ID,file_path=rel_path,start_line=node_line(node),end_line=node_end_line(node),qualified_name=qualified,parent_symbol=parent,signature=make_signature(node,source),docstring=python_docstring(node,source)));body=field(node,E)
			for child in named_children(body)if body is not A else[]:visit(child,class_stack,[*function_stack,name])
			return
		for child in named_children(node):visit(child,class_stack,function_stack)
	visit(root,[],[])
	for node in _walk(root):
		if node.type=='import_statement':
			statement=node_text(node,source);payload=statement[len(C):].strip()
			for item in payload.split(','):
				item=item.strip();match=_IMPORT_ITEM_RE.match(item)
				if not match:continue
				module=match.group(B);alias=match.group('alias');result.imports.append(ImportRecord(source_file=rel_path,raw=statement,module=module,names=[alias or module.split(_A)[-1]],kind=C,line=node_line(node),resolution=D if module.startswith(_A)else E,evidence=item))
		elif node.type=='import_from_statement':
			statement=node_text(node,source);match=_FROM_RE.match(statement.strip())
			if not match:continue
			module=match.group(B);raw_names=match.group('names').strip().strip('()');names:list[str]=[]
			for piece in raw_names.split(','):
				piece=piece.strip()
				if not piece:continue
				alias_match=re.match('^(\\w+|\\*)(?:\\s+as\\s+\\w+)?$',piece);names.append(alias_match.group(1)if alias_match else piece)
			result.imports.append(ImportRecord(source_file=rel_path,raw=statement,module=module,names=names,kind=C,line=node_line(node),resolution=D if module.startswith(_A)else E,evidence=statement.strip()))
	return result
def _walk(node):
	stack=[node]
	while stack:current=stack.pop();yield current;stack.extend(reversed([child for child in current.children if child.is_named]))
def _module_name(rel_path:str)->str:
	path=rel_path[:-3]if rel_path.endswith('.py')else rel_path;parts=path.split('/')
	if parts and parts[-1]=='__init__':parts=parts[:-1]
	return _A.join(part for part in parts if part)