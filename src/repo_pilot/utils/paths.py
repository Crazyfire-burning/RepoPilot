'路径安全工具。\n\nRepoPilot 的所有文件访问都必须经过这里，防止：\n- ``..`` 越界、绝对路径、Windows 盘符、UNC 路径；\n- 符号链接跳出工作副本；\n- 上传文件名直接决定写盘位置。\n'
from __future__ import annotations
import re
from pathlib import Path,PurePosixPath
_WINDOWS_DRIVE=re.compile('^[a-zA-Z]:')
class PathSecurityError(ValueError):'路径不符合安全约束。'
def _reject(message:str)->None:raise PathSecurityError(message)
def normalize_rel_path(raw:str|Path,*,allow_empty:bool=False)->str:
	'把外部输入规范化为安全的 POSIX 相对路径。\n\n    拒绝绝对路径、盘符、UNC、``..``、NUL 字符与空路径。\n    返回值形如 ``src/pkg/mod.py``。\n    ';A='路径为空'
	if isinstance(raw,Path):raw=raw.as_posix()
	if raw is None:_reject(A)
	text=str(raw).strip().replace('\\','/')
	if'\x00'in text:_reject('路径包含非法字符')
	if text.startswith('/')or text.startswith('//'):_reject(f"拒绝绝对路径：{raw!r}")
	if _WINDOWS_DRIVE.match(text):_reject(f"拒绝盘符路径：{raw!r}")
	if text.startswith('~'):_reject(f"拒绝用户目录路径：{raw!r}")
	if not text:
		if allow_empty:return''
		_reject(A)
	parts:list[str]=[]
	for part in PurePosixPath(text).parts:
		if part in('','.'):continue
		if part=='..':_reject(f"拒绝路径穿越：{raw!r}")
		if part.endswith(':')or':'in part:_reject(f"拒绝包含冒号的路径片段：{part!r}")
		parts.append(part)
	if not parts and not allow_empty:_reject(A)
	return'/'.join(parts)
def ensure_within(root:Path,candidate:Path)->Path:
	'确认 ``candidate`` 解析后仍位于 ``root`` 内，返回解析后的路径。';root_resolved=Path(root).expanduser().resolve();cand_resolved=Path(candidate).expanduser().resolve()
	if not _same_drive(root_resolved,cand_resolved):raise PathSecurityError(f"路径不在工作区内：{candidate}")
	if cand_resolved!=root_resolved and root_resolved not in cand_resolved.parents:raise PathSecurityError(f"路径不在工作区内：{candidate}")
	return cand_resolved
def _same_drive(a:Path,b:Path)->bool:return str(a.drive).lower()==str(b.drive).lower()
def safe_join(root:Path,rel_path:str,*,must_exist:bool=False)->Path:
	'把相对路径安全地拼接到 ``root`` 下。';rel=normalize_rel_path(rel_path);root_path=Path(root).expanduser().resolve();candidate=root_path.joinpath(*rel.split('/'))
	try:resolved=candidate.resolve(strict=must_exist)
	except FileNotFoundError as exc:raise PathSecurityError(f"路径不存在：{rel_path}")from exc
	if resolved!=root_path and root_path not in resolved.parents:_reject(f"路径不在工作区内：{rel_path}")
	if str(resolved.drive).lower()!=str(root_path.drive).lower():_reject(f"路径跨盘符：{rel_path}")
	return resolved
def to_posix(path:Path|str,root:Path)->str:
	'把绝对路径转换为相对 ``root`` 的 POSIX 字符串。'
	try:relative=Path(path).resolve().relative_to(Path(root).resolve())
	except ValueError as exc:raise PathSecurityError(f"路径不在工作区内：{path}")from exc
	return relative.as_posix()
def is_ignored_path(rel_path:str,ignored_dirs:frozenset[str],ignored_files:frozenset[str])->bool:
	'根据任意层级的目录名/文件名判断是否忽略。';parts=PurePosixPath(rel_path).parts
	if any(part in ignored_dirs for part in parts[:-1]):return True
	return bool(parts)and parts[-1]in ignored_files
def is_ignored_file(name:str,ignored_files:frozenset[str])->bool:return name in ignored_files