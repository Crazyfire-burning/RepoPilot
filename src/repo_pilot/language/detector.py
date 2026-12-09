'语言识别：以扩展名为主，内容特征为辅。'
from __future__ import annotations
_A=None
import re
from pathlib import Path
from repo_pilot.language.registry import EXTENSION_MAP,HEADER_EXTENSIONS
_SHEBANG_PYTHON=re.compile(b'^#!.*\\bpython[\\d.]*\\b',re.IGNORECASE)
_SHEBANG_NODE=re.compile(b'^#!.*\\bnode\\b')
_CPP_HINTS=re.compile(b'\\b(class|namespace|template\\s*<|std::|public:|private:|#include\\s*<iostream>)')
def detect_language(rel_path:str,path:Path|_A=_A,content:bytes|_A=_A)->str:
	A='unknown';suffix=Path(rel_path).suffix.lower()
	if suffix in HEADER_EXTENSIONS:
		sample=content
		if sample is _A and path is not _A:
			try:sample=path.read_bytes()[:8192]
			except OSError:sample=b''
		return'cpp'if sample and _CPP_HINTS.search(sample)else'c'
	if suffix in EXTENSION_MAP:return EXTENSION_MAP[suffix]
	name=Path(rel_path).name.lower()
	if name in{'sconstruct','sconscript'}or name.startswith('makefile'):return A
	sample=content
	if sample is _A and path is not _A:
		try:
			with path.open('rb')as handle:sample=handle.read(2048)
		except OSError:sample=b''
	if sample:
		if _SHEBANG_PYTHON.match(sample):return'python'
		if _SHEBANG_NODE.match(sample):return'javascript'
	return A