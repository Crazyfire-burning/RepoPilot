'语言适配器接口与解析结果数据结构。'
from __future__ import annotations
_A=None
from abc import ABC,abstractmethod
from dataclasses import dataclass,field
from typing import Any
from repo_pilot.schemas.project import DiagnosticRecord,EntryPoint,ImportRecord,SymbolRecord
@dataclass
class ParsedSource:language_id:str;source:bytes;rel_path:str;tree:Any|_A=_A;load_error:str|_A=_A;parse_errors:int=0;used_fallback:bool=False;diagnostics:list[DiagnosticRecord]=field(default_factory=list)
@dataclass
class ExtractionResult:symbols:list[SymbolRecord]=field(default_factory=list);imports:list[ImportRecord]=field(default_factory=list);diagnostics:list[DiagnosticRecord]=field(default_factory=list);entrypoints:list[EntryPoint]=field(default_factory=list)
class BaseLanguageAdapter(ABC):
	'每种语言实现同一套接口，便于索引层统一处理。';language_id:str='unknown';extensions:set[str]=set()
	@abstractmethod
	def parse(self,rel_path:str,source:bytes)->ParsedSource:'返回语法树或解析诊断。'
	@abstractmethod
	def extract_symbols(self,parsed:ParsedSource)->list[SymbolRecord]:'提取统一格式的符号。'
	@abstractmethod
	def extract_imports(self,parsed:ParsedSource)->list[ImportRecord]:'提取显式 import / include 关系。'
	def extract(self,parsed:ParsedSource)->ExtractionResult:result=ExtractionResult(symbols=self.extract_symbols(parsed),imports=self.extract_imports(parsed),diagnostics=list(parsed.diagnostics),entrypoints=[]);return result