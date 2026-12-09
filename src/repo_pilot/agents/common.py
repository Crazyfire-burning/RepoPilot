'Agent 公共工具：证据生成、标识符抽取、工具调用封装。'
from __future__ import annotations
_C='count'
_B='module'
_A='error'
import re
from typing import Any
from repo_pilot.schemas.issue import Evidence
from repo_pilot.tools.registry import ToolRegistry
STOPWORDS={'the','and','for','with','this','that','from','into','when','why','how','what','please','help','code','file','files','project','repo','bug','fix','issue',_A,'function','class','method',_B,'find','explain','understand','look','check','there','here','which','where','does','not','but','you','our','its','has','have','can','will','should','would','about','into','over','under','after','before'}
_FILE_HINT_RE=re.compile('[\\w./\\\\-]+\\.(?:py|pyw|java|js|jsx|ts|tsx|mjs|cjs|c|h|cpp|cc|cxx|hpp|json|toml|yml|yaml|xml|md)')
_IDENT_RE=re.compile('[A-Za-z_$][\\w$]*(?:\\.[A-Za-z_$][\\w$]*)*')
_CJK_RE=re.compile('[\\u4e00-\\u9fff]{2,}')
def extract_identifiers(text:str,*,limit:int=8)->list[str]:
	'从自然语言请求中抽取可用于检索的标识符与文件名。';results:list[str]=[]
	for hint in _FILE_HINT_RE.findall(text or''):
		normalized=hint.replace('\\','/').split('/')[-1]
		if normalized and normalized not in results:results.append(normalized)
	for token in _IDENT_RE.findall(text or''):
		if len(token)<3:continue
		if token.lower()in STOPWORDS:continue
		if token.isdigit():continue
		if token not in results:results.append(token)
	for phrase in _CJK_RE.findall(text or''):
		cleaned=phrase.strip()
		if 2<=len(cleaned)<=12 and cleaned not in results:results.append(cleaned)
	results.sort(key=lambda item:(-len(item),item));return results[:limit]
def file_hints(text:str)->list[str]:
	hints=[]
	for hint in _FILE_HINT_RE.findall(text or''):
		name=hint.replace('\\','/').split('/')[-1]
		if name and name not in hints:hints.append(name)
	return hints
def evidence_from_tool_result(tool:str,args:dict[str,Any],result:dict[str,Any],*,counter:list[int],source:str='local')->list[Evidence]:
	L='source_file';K='confidence';J='content';I='qualified_name';H='kind';G='end_line';F='start_line';E='symbol';D='line';C='name';B='items';A='path'
	if not result.get('ok'):return[]
	items:list[Evidence]=[]
	def next_id()->str:counter[0]+=1;return f"ev-{counter[0]}"
	if tool=='find_symbol':
		for item in(result.get(B)or[])[:12]:items.append(Evidence(evidence_id=next_id(),kind=E,path=item.get(A,''),start_line=item.get(F),end_line=item.get(G),snippet=(item.get('signature')or f"{item.get(H)} {item.get(C)}")[:500],description=f"{item.get(H)} 定义：{item.get(I)or item.get(C)}",tool=tool,source=source,confidence=.9))
	elif tool=='get_symbol_context':symbol=result.get(E)or{};items.append(Evidence(evidence_id=next_id(),kind=E,path=symbol.get(A,''),start_line=symbol.get(F),end_line=symbol.get(G),snippet=(result.get(J)or'')[:1200],description=f"符号上下文：{symbol.get(I)or symbol.get(C)}",tool=tool,source=source,confidence=.9))
	elif tool=='search_code':
		for item in(result.get(B)or[])[:10]:items.append(Evidence(evidence_id=next_id(),kind='search',path=item.get(A,''),start_line=item.get(D),end_line=item.get(D),snippet=(item.get('text')or'')[:500],description=f"检索命中：{args.get("query")}",tool=tool,source=source,confidence=.7))
	elif tool=='read_file':items.append(Evidence(evidence_id=next_id(),kind='file',path=result.get(A,''),start_line=result.get(F),end_line=result.get(G),snippet=(result.get(J)or'')[:1200],description=f"文件内容（{result.get("language","unknown")}）",tool=tool,source=source,confidence=.85))
	elif tool=='get_entrypoints':
		for item in(result.get(B)or[])[:15]:items.append(Evidence(evidence_id=next_id(),kind='entrypoint',path=item.get(A,''),start_line=item.get(D),snippet=f"{item.get(C)} | {item.get("rule")} | 置信度 {item.get(K)}",description=item.get('description')or'入口候选',tool=tool,source=source,confidence=float(item.get(K)or .6)))
	elif tool=='get_dependencies':
		for item in(result.get(B)or[])[:15]:
			if _B in item and _C in item and L not in item:continue
			items.append(Evidence(evidence_id=next_id(),kind='import',path=item.get(L,''),start_line=item.get(D),snippet=f"{item.get(_B)} -> {item.get("resolved_path")or item.get("resolution")}"[:300],description='显式 import/include 关系',tool=tool,source=source,confidence=.8))
	return items
class ToolSession:
	'Agent 的工具调用封装：统一记录 trace，便于 UI 与报告追溯。'
	def __init__(self,registry:ToolRegistry,*,source:str='local')->None:self.registry=registry;self.source=source;(self.trace):list[dict[str,Any]]=[];(self.results):list[tuple[str,dict[str,Any],dict[str,Any]]]=[]
	def call(self,tool:str,arguments:dict[str,Any]|None=None)->dict[str,Any]:result=self.registry.call(tool,arguments or{});self.trace.append({'tool':tool,'args':arguments or{},'ok':bool(result.get('ok')),'source':self.source,_A:result.get(_A),_C:result.get(_C)});self.results.append((tool,arguments or{},result));return result
	def build_evidence(self)->list[Evidence]:
		counter=[0];evidence:list[Evidence]=[];seen:set[tuple]=set()
		for(tool,args,result)in self.results:
			for item in evidence_from_tool_result(tool,args,result,counter=counter,source=self.source):
				key=item.kind,item.path,item.start_line,item.snippet[:80]
				if key in seen:continue
				seen.add(key);evidence.append(item)
		return evidence[:40]