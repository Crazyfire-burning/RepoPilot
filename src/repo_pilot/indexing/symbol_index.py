'符号索引：按名称、类型、文件查询定义位置。'
from __future__ import annotations
_A=None
import json
from pathlib import Path
from repo_pilot.schemas.project import SymbolRecord
class SymbolIndex:
	def __init__(self,symbols:list[SymbolRecord])->_A:
		self.symbols=symbols;self._by_id={symbol.symbol_id:symbol for symbol in symbols};(self._by_file):dict[str,list[SymbolRecord]]={}
		for symbol in symbols:self._by_file.setdefault(symbol.file_path,[]).append(symbol)
	@classmethod
	def from_jsonl(cls,path:Path)->'SymbolIndex':
		symbols:list[SymbolRecord]=[]
		if Path(path).exists():
			for line in Path(path).read_text(encoding='utf-8').splitlines():
				if line.strip():
					try:symbols.append(SymbolRecord.model_validate(json.loads(line)))
					except(json.JSONDecodeError,ValueError):continue
		return cls(symbols)
	def get(self,symbol_id:str)->SymbolRecord|_A:return self._by_id.get(symbol_id)
	def in_file(self,rel_path:str)->list[SymbolRecord]:return sorted(self._by_file.get(rel_path,[]),key=lambda item:item.start_line)
	def find(self,name:str,*,kind:str|_A=_A,exact:bool=False,limit:int=50)->list[SymbolRecord]:
		query=(name or'').strip()
		if not query:return[]
		lowered=query.lower();matches:list[SymbolRecord]=[]
		for symbol in self.symbols:
			if kind and symbol.kind!=kind:continue
			symbol_name=symbol.name.lower();qualified=symbol.qualified_name.lower()
			if exact:matched=symbol_name==lowered or qualified==lowered
			else:matched=lowered in symbol_name or lowered in qualified
			if matched:matches.append(symbol)
		matches.sort(key=_rank_key(lowered));return matches[:limit]
	def qualified(self,qualified_name:str)->SymbolRecord|_A:
		for symbol in self.symbols:
			if symbol.qualified_name==qualified_name:return symbol
	def kinds(self)->dict[str,int]:
		counts:dict[str,int]={}
		for symbol in self.symbols:counts[symbol.kind]=counts.get(symbol.kind,0)+1
		return counts
def _rank_key(query:str):
	def key(symbol:SymbolRecord):name=symbol.name.lower();exact=0 if name==query else 1;prefix=0 if name.startswith(query)else 1;kind_rank=0 if symbol.kind in{'class','function','method','interface','struct','enum'}else 1;return exact,prefix,kind_rank,symbol.file_path,symbol.start_line
	return key