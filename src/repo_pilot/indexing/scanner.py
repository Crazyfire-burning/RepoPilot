'文件扫描器：遍历、语言识别、hash 与文件清单。'
from __future__ import annotations
_D='warning'
_C='scanner'
_B=None
_A=False
import os
from dataclasses import dataclass,field
from pathlib import Path
from repo_pilot.config import Settings,get_settings
from repo_pilot.language.detector import detect_language
from repo_pilot.language.registry import is_supported
from repo_pilot.schemas.project import DiagnosticRecord,FileRecord
from repo_pilot.utils.hashing import hash_bytes
from repo_pilot.utils.paths import to_posix
from repo_pilot.workspace.file_access import decode_text,is_binary_file
@dataclass
class ScanResult:
	files:list[FileRecord]=field(default_factory=list);diagnostics:list[DiagnosticRecord]=field(default_factory=list);total_bytes:int=0;binary_count:int=0;skipped_symlinks:int=0;warnings:list[str]=field(default_factory=list)
	@property
	def code_files(self)->list[FileRecord]:return[record for record in self.files if record.indexed and not record.is_binary]
def scan_project(root:Path,settings:Settings|_B=_B)->ScanResult:
	settings=settings or get_settings();root=Path(root).resolve();result=ScanResult()
	if not root.is_dir():result.diagnostics.append(DiagnosticRecord(path='.',severity='error',message='项目目录不存在',source=_C));return result
	ignored_dirs=settings.ignored_dirs;ignored_files=settings.ignored_files
	for(current,dir_names,file_names)in os.walk(root,topdown=True,followlinks=_A):
		current_path=Path(current);dir_names[:]=sorted(name for name in dir_names if name not in ignored_dirs and not(current_path/name).is_symlink())
		for file_name in sorted(file_names):
			path=current_path/file_name;rel=to_posix(path,root)
			if path.is_symlink():result.skipped_symlinks+=1;continue
			if file_name in ignored_files:continue
			try:size=path.stat().st_size
			except OSError as exc:result.diagnostics.append(DiagnosticRecord(path=rel,severity=_D,message=f"无法读取文件信息：{exc}"));continue
			record=_scan_one(root,path,rel,size,settings,result)
			if record is not _B:
				result.files.append(record);result.total_bytes+=size
				if len(result.files)>settings.max_files:result.warnings.append(f"文件数超过扫描上限 {settings.max_files}，已停止");return result
	result.warnings.extend(sorted(set(result.warnings)));return result
def _scan_one(root:Path,path:Path,rel:str,size:int,settings:Settings,result:ScanResult)->FileRecord|_B:
	A='';language=detect_language(rel,path);binary=path.suffix.lower()in settings.binary_extensions or is_binary_file(path)
	if binary:result.binary_count+=1;return FileRecord(path=rel,language=language,size_bytes=size,lines=0,sha256=A,encoding=A,is_binary=True,indexed=_A,note='二进制文件，未索引')
	if size>settings.max_file_bytes:result.warnings.append(f"{rel} 超过单文件索引上限，已跳过内容解析");return FileRecord(path=rel,language=language,size_bytes=size,lines=0,sha256=A,encoding=A,is_binary=_A,indexed=_A,note='文件过大，仅登记未索引')
	try:raw=path.read_bytes()
	except OSError as exc:result.diagnostics.append(DiagnosticRecord(path=rel,severity=_D,message=f"读取失败：{exc}",source=_C));return FileRecord(path=rel,language=language,size_bytes=size,lines=0,sha256=A,is_binary=_A,indexed=_A,note='读取失败')
	text=decode_text(raw);lines=text.count('\n')+(1 if text and not text.endswith('\n')else 0)
	if not is_supported(language)and language!='unknown':result.diagnostics.append(DiagnosticRecord(path=rel,severity='info',message=f"语言 {language} 暂不支持符号索引",source=_C))
	return FileRecord(path=rel,language=language,size_bytes=size,lines=lines,sha256=hash_bytes(raw),encoding='utf-8',is_binary=_A,indexed=True)