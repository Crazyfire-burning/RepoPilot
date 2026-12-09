'索引构建与加载：files / symbols / imports / relations / diagnostics。'
from __future__ import annotations
_P='manifest.json'
_O='diagnostics.jsonl'
_N='relations.jsonl'
_M='imports.jsonl'
_L='symbols.jsonl'
_K='files.jsonl'
_J='include'
_I='unknown'
_H='internal'
_G='.java'
_F='utf-8'
_E='.py'
_D=True
_C='.'
_B='/'
_A=None
import json,posixpath,tempfile
from collections import Counter
from dataclasses import dataclass,field
from datetime import datetime,timezone
from pathlib import Path
from repo_pilot.config import Settings,get_settings
from repo_pilot.indexing.entrypoints import detect_config_entrypoints,detect_file_entrypoints
from repo_pilot.indexing.relation_index import RelationIndex
from repo_pilot.indexing.scanner import scan_project
from repo_pilot.indexing.symbol_index import SymbolIndex
from repo_pilot.indexing.test_discovery import discover_test_commands,merge_validation_commands
from repo_pilot.language.registry import get_adapter,is_supported
from repo_pilot.schemas.project import DiagnosticRecord,EntryPoint,FileRecord,ImportRecord,IndexManifest,ProjectMetadata,ProjectSummary,RelationRecord,SymbolRecord
from repo_pilot.schemas.repair import ValidationCommand
from repo_pilot.utils.logging import get_logger
from repo_pilot.utils.hashing import new_id
from repo_pilot.workspace.metadata import read_project_metadata,update_project_metadata
logger=get_logger('indexing')
_JS_EXTENSIONS='.ts','.tsx','.js','.jsx','.mjs','.cjs'
_INDEX_CACHE:dict[str,tuple[str,'IndexBundle']]={}
class IndexNotAvailableError(FileNotFoundError):0
@dataclass
class IndexBundle:
	project_id:str;manifest:IndexManifest;files:list[FileRecord]=field(default_factory=list);symbols:list[SymbolRecord]=field(default_factory=list);imports:list[ImportRecord]=field(default_factory=list);relations:list[RelationRecord]=field(default_factory=list);diagnostics:list[DiagnosticRecord]=field(default_factory=list)
	@property
	def symbol_index(self)->SymbolIndex:
		if getattr(self,'_symbol_index',_A)is _A:self._symbol_index=SymbolIndex(self.symbols)
		return self._symbol_index
	@property
	def relation_index(self)->RelationIndex:
		if getattr(self,'_relation_index',_A)is _A:self._relation_index=RelationIndex(self.imports,self.relations)
		return self._relation_index
	@property
	def entrypoints(self)->list[EntryPoint]:return self.manifest.entrypoints
	@property
	def test_commands(self)->list[ValidationCommand]:return self.manifest.test_commands
def build_index(project_id:str,settings:Settings|_A=_A,*,root:Path|_A=_A,update_metadata:bool=_D)->IndexManifest:
	settings=settings or get_settings();project_root=settings.projects_dir/project_id;working=Path(root)if root is not _A else project_root/'working';index_dir=project_root/'index';index_dir.mkdir(parents=_D,exist_ok=_D);logger.info('开始构建索引：%s',project_id);scan=scan_project(working,settings);file_paths={record.path for record in scan.files};symbols:list[SymbolRecord]=[];imports:list[ImportRecord]=[];diagnostics:list[DiagnosticRecord]=list(scan.diagnostics);entrypoints:list[EntryPoint]=[];warnings:list[str]=list(scan.warnings)
	for record in scan.files:
		if not record.indexed or record.is_binary or record.language==_I:continue
		if not is_supported(record.language):continue
		path=working/record.path
		try:raw=path.read_bytes()
		except OSError as exc:diagnostics.append(DiagnosticRecord(path=record.path,severity='error',message=f"读取失败：{exc}",source='indexer'));continue
		adapter=get_adapter(record.language)
		if adapter is _A:continue
		try:
			parsed=adapter.parse(record.path,raw);extraction=adapter.extract(parsed)
		except Exception as exc:
			diagnostics.append(DiagnosticRecord(path=record.path,severity='error',message=f"解析失败：{type(exc).__name__}: {exc}",source='parser'));continue
		for symbol in extraction.symbols:symbol.language=record.language
		symbols.extend(extraction.symbols);imports.extend(extraction.imports);diagnostics.extend(extraction.diagnostics);text=raw.decode(_F,errors='replace');entrypoints.extend(detect_file_entrypoints(record.path,record.language,text,extraction.symbols))
	entrypoints.extend(detect_config_entrypoints(working,file_paths));entrypoints=_dedupe_entrypoints(entrypoints);_resolve_imports(imports,file_paths);relations=[RelationRecord(from_path=record.source_file,to_path=record.resolved_path,kind='includes'if record.kind==_J else'imports',name=record.module,line=record.line,resolution=_H)for record in imports if record.resolved_path];diagnostics=_dedupe_diagnostics(diagnostics)
	if len(diagnostics)>2000:warnings.append(f"诊断信息超过 2000 条，已截断（原始 {len(diagnostics)} 条）");diagnostics=diagnostics[:2000]
	discovered=discover_test_commands(working,settings);metadata:ProjectMetadata|_A=_A
	try:metadata=read_project_metadata(project_root)
	except(FileNotFoundError,ValueError):metadata=_A
	existing=metadata.validation_commands if metadata else[];commands=merge_validation_commands(existing,discovered);language_counts:Counter[str]=Counter()
	for record in scan.files:
		if record.is_binary:continue
		language_counts[record.language]+=1
	indexed_at=datetime.now(timezone.utc).isoformat(timespec='seconds');manifest=IndexManifest(project_id=project_id,indexed_at=indexed_at,cache_token=new_id('idx-',8),file_count=len(scan.files),indexed_file_count=sum(1 for record in scan.files if record.indexed),symbol_count=len(symbols),import_count=len(imports),relation_count=len(relations),diagnostic_count=len(diagnostics),languages=dict(language_counts),entrypoints=entrypoints,test_commands=commands,warnings=warnings);_write_jsonl(index_dir/_K,scan.files);_write_jsonl(index_dir/_L,symbols);_write_jsonl(index_dir/_M,imports);_write_jsonl(index_dir/_N,relations);_write_jsonl(index_dir/_O,diagnostics);_write_json(index_dir/_P,manifest.model_dump(mode='json'));bundle=IndexBundle(project_id=project_id,manifest=manifest,files=scan.files,symbols=symbols,imports=imports,relations=relations,diagnostics=diagnostics);_INDEX_CACHE[project_id]=indexed_at,bundle
	if update_metadata:
		try:update_project_metadata(project_root,index_status='ready',indexed_at=indexed_at,language_stats=dict(language_counts),validation_commands=commands,file_count=len(scan.files),warnings=sorted(set([*(metadata.warnings if metadata else[]),*warnings]))[:50])
		except FileNotFoundError:logger.warning('项目元数据缺失，跳过索引状态回写：%s',project_id)
	logger.info('索引完成：%s，文件 %s，符号 %s，导入 %s，诊断 %s',project_id,len(scan.files),len(symbols),len(imports),len(diagnostics));return manifest
def load_index(project_id:str,settings:Settings|_A=_A)->IndexBundle:
	settings=settings or get_settings();index_dir=settings.projects_dir/project_id/'index';manifest_path=index_dir/_P
	if not manifest_path.exists():raise IndexNotAvailableError(f"项目尚未建立索引：{project_id}")
	manifest_raw=manifest_path.read_text(encoding=_F);manifest=IndexManifest.model_validate(json.loads(manifest_raw));cached=_INDEX_CACHE.get(project_id)
	if cached and cached[0]==manifest.indexed_at:return cached[1]
	files=_read_jsonl(index_dir/_K,FileRecord);symbols=_read_jsonl(index_dir/_L,SymbolRecord);imports=_read_jsonl(index_dir/_M,ImportRecord);relations=_read_jsonl(index_dir/_N,RelationRecord);diagnostics=_read_jsonl(index_dir/_O,DiagnosticRecord);bundle=IndexBundle(project_id=project_id,manifest=manifest,files=files,symbols=symbols,imports=imports,relations=relations,diagnostics=diagnostics);_INDEX_CACHE[project_id]=manifest.indexed_at,bundle;return bundle
def clear_index_cache(project_id:str|_A=_A)->_A:
	if project_id is _A:_INDEX_CACHE.clear()
	else:_INDEX_CACHE.pop(project_id,_A)
def build_project_summary(project_id:str,bundle:IndexBundle,metadata:ProjectMetadata)->ProjectSummary:
	language_counts:Counter[str]=Counter();language_lines:Counter[str]=Counter()
	for record in bundle.files:
		if record.is_binary:continue
		language_counts[record.language]+=1;language_lines[record.language]+=record.lines
	top_level_dirs=sorted({record.path.split(_B)[0]for record in bundle.files if _B in record.path});return ProjectSummary(project_id=project_id,name=metadata.name,file_count=len(bundle.files),code_file_count=sum(1 for record in bundle.files if record.indexed and record.language!=_I),total_lines=sum(language_lines.values()),total_bytes=sum(record.size_bytes for record in bundle.files),symbol_count=len(bundle.symbols),import_count=len(bundle.imports),languages=dict(language_counts),language_lines=dict(language_lines),top_level_dirs=top_level_dirs[:40],entrypoints=bundle.entrypoints[:50],diagnostics_count=len(bundle.diagnostics),indexed_at=bundle.manifest.indexed_at,test_commands=bundle.test_commands,warnings=list(bundle.manifest.warnings),notes=['第一版为语法级索引，不承诺完整类型推导、动态调用图与数据流分析。','所有结论均需以文件路径与行号为准；无法解析的第三方依赖标注为 external。'])
def _resolve_imports(imports:list[ImportRecord],file_paths:set[str])->_A:
	python_map=_module_map(path for path in file_paths if path.endswith(_E));java_map=_module_map(path for path in file_paths if path.endswith(_G))
	for record in imports:
		try:resolved=_resolve_one(record,file_paths,python_map,java_map)
		except Exception:resolved=_A
		if resolved:record.resolved_path=resolved;record.resolution=_H
		elif record.resolution==_H:record.resolution='unresolved'
def _resolve_one(record:ImportRecord,file_paths:set[str],python_map:dict[str,list[str]],java_map:dict[str,list[str]])->str|_A:
	source=record.source_file;module=record.module;extension=posixpath.splitext(source)[1].lower()
	if extension in{_E,'.pyw'}:return _resolve_python(record,file_paths,python_map)
	if extension==_G:
		resolved=_lookup_module(java_map,module.rstrip('.*'))
		if resolved:return resolved
		parts=module.rstrip('.*').split(_C)
		for end in range(len(parts)-1,0,-1):
			suffix=_B.join(parts[:end])+_G;matches=[path for path in file_paths if path.endswith(suffix)]
			if matches:return sorted(matches,key=len)[0]
		return
	if extension in{'.js','.jsx','.mjs','.cjs','.ts','.tsx'}:return _resolve_js(record,file_paths)
	if extension in{'.c','.h','.cpp','.cc','.cxx','.hpp','.hh','.hxx'}:return _resolve_c(record,file_paths)
	return _find_by_suffix(file_paths,module)
def _resolve_python(record:ImportRecord,file_paths:set[str],python_map:dict[str,list[str]])->str|_A:
	A='__init__.py';module=record.module;source_dir=posixpath.dirname(record.source_file)
	if module.startswith(_C):
		level=len(module)-len(module.lstrip(_C));name=module.lstrip(_C);base_parts=source_dir.split(_B)if source_dir else[];up=level-1
		if up>len(base_parts):return
		parent_parts=base_parts[:len(base_parts)-up]if up else base_parts;rel=name.replace(_C,_B)if name else'';candidates:list[str]=[]
		if rel:candidates.append(_B.join([*parent_parts,rel+_E]));candidates.append(_B.join([*parent_parts,rel,A]))
		else:
			candidates.append(_B.join([*parent_parts,A]))
			for imported_name in record.names:candidates.append(_B.join([*parent_parts,imported_name+_E]));candidates.append(_B.join([*parent_parts,imported_name,A]))
		for candidate in candidates:
			normalized=posixpath.normpath(candidate)
			if normalized in file_paths:return normalized
		return
	dotted=module.strip();resolved=_lookup_module(python_map,dotted)
	if resolved:return resolved
	parts=dotted.split(_C)
	for end in range(len(parts),0,-1):
		suffix=_B.join(parts[:end])+_E;matches=[path for path in file_paths if path.endswith(suffix)]
		if matches:return sorted(matches,key=len)[0]
def _resolve_js(record:ImportRecord,file_paths:set[str])->str|_A:
	module=record.module
	if not module.startswith(_C):return
	base_dir=posixpath.dirname(record.source_file);joined=posixpath.normpath(posixpath.join(base_dir,module))
	if joined.startswith('../')or joined=='..':return
	candidates=[joined]
	for extension in _JS_EXTENSIONS:candidates.append(joined+extension);candidates.append(joined+'/index'+extension)
	for candidate in candidates:
		if candidate in file_paths:return candidate
def _resolve_c(record:ImportRecord,file_paths:set[str])->str|_A:
	module=record.module.replace('\\',_B).lstrip('./');base_dir=posixpath.dirname(record.source_file);candidates=[posixpath.normpath(posixpath.join(base_dir,module)),module,posixpath.normpath(posixpath.join(_J,module)),posixpath.normpath(posixpath.join('src',module))]
	for candidate in candidates:
		if candidate in file_paths:return candidate
	return _find_by_suffix(file_paths,module)
def _lookup_module(mapping:dict[str,list[str]],module:str)->str|_A:
	if not module:return
	matches=mapping.get(module)
	if not matches:return
	return sorted(matches,key=lambda path:(len(path),path))[0]
def _module_map(paths)->dict[str,list[str]]:
	A='.__init__';mapping:dict[str,list[str]]={}
	for path in paths:
		if path.endswith(_E):
			dotted=path[:-3].replace(_B,_C)
			if dotted.endswith(A):dotted=dotted[:-len(A)]
		elif path.endswith(_G):dotted=path[:-5].replace(_B,_C)
		else:continue
		parts=dotted.split(_C)
		for index in range(len(parts)):key=_C.join(parts[index:]);mapping.setdefault(key,[]).append(path)
	return mapping
def _find_by_suffix(file_paths:set[str],module:str)->str|_A:
	module=module.strip().replace('\\',_B)
	if not module:return
	matches=[path for path in file_paths if path==module or path.endswith(_B+module)];return sorted(matches,key=lambda item:(len(item),item))[0]if matches else _A
def _write_jsonl(path:Path,records:list)->_A:
	path.parent.mkdir(parents=_D,exist_ok=_D);handle,temp_name=tempfile.mkstemp(prefix=f".{path.name}.",suffix='.tmp',dir=path.parent)
	try:
		with open(handle,'w',encoding=_F,newline='\n')as stream:
			for record in records:data=record.model_dump(mode='json')if hasattr(record,'model_dump')else record;stream.write(json.dumps(data,ensure_ascii=False)+'\n')
		Path(temp_name).replace(path)
	except Exception:
		try:Path(temp_name).unlink()
		except OSError:0
		raise
def _write_json(path:Path,data)->_A:
	path.parent.mkdir(parents=_D,exist_ok=_D);handle,temp_name=tempfile.mkstemp(prefix=f".{path.name}.",suffix='.tmp',dir=path.parent)
	try:
		with open(handle,'w',encoding=_F,newline='\n')as stream:json.dump(data,stream,ensure_ascii=False,indent=2)
		Path(temp_name).replace(path)
	except Exception:
		try:Path(temp_name).unlink()
		except OSError:0
		raise
def _read_jsonl(path:Path,model)->list:
	if not path.exists():return[]
	records=[]
	for line in path.read_text(encoding=_F).splitlines():
		if not line.strip():continue
		try:records.append(model.model_validate(json.loads(line)))
		except(json.JSONDecodeError,ValueError):continue
	return records
def _dedupe_diagnostics(records:list[DiagnosticRecord])->list[DiagnosticRecord]:
	seen:set[tuple]=set();result:list[DiagnosticRecord]=[]
	for record in records:
		key=record.path,record.line,record.message
		if key in seen:continue
		seen.add(key);result.append(record)
	result.sort(key=lambda item:(item.path,item.line or 0,item.severity));return result
def _dedupe_entrypoints(records:list[EntryPoint])->list[EntryPoint]:
	seen:set[tuple]=set();result:list[EntryPoint]=[]
	for record in records:
		key=record.path,record.kind,record.name
		if key in seen:continue
		seen.add(key);result.append(record)
	result.sort(key=lambda item:(-item.confidence,item.path,item.line or 0));return result