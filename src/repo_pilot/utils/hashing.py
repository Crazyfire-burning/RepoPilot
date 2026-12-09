'哈希与 ID 生成。'
from __future__ import annotations
_A='utf-8'
import hashlib,uuid
from pathlib import Path
def hash_bytes(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def hash_text(text:str)->str:return hash_bytes(text.encode(_A,errors='replace'))
def hash_file(path:Path,chunk_size:int=1048576)->str:
	digest=hashlib.sha256()
	with Path(path).open('rb')as handle:
		while(chunk:=handle.read(chunk_size)):digest.update(chunk)
	return digest.hexdigest()
def new_id(prefix:str='',length:int=12)->str:token=uuid.uuid4().hex[:length];return f"{prefix}{token}"if prefix else token
def symbol_id(language:str,rel_path:str,qualified_name:str,start_line:int)->str:raw=f"{language}|{rel_path}|{qualified_name}|{start_line}";return hashlib.sha1(raw.encode(_A)).hexdigest()[:16]
def patch_hash(diff_text:str)->str:return hashlib.sha256(diff_text.encode(_A)).hexdigest()[:32]