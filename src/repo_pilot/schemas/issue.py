'Schema：问题诊断与证据。'
from __future__ import annotations
_C='hypothesis'
_B='medium'
_A=None
from typing import Literal
from pydantic import BaseModel,Field
EvidenceKind=Literal['file','symbol','search','import','entrypoint','test','note']
class Evidence(BaseModel):evidence_id:str;kind:EvidenceKind;path:str;start_line:int|_A=_A;end_line:int|_A=_A;snippet:str='';description:str='';tool:str='';source:Literal['local','mcp','system']='local';confidence:float=.7
class SymbolRef(BaseModel):name:str;kind:str;path:str;start_line:int;end_line:int
class CodeIssue(BaseModel):issue_id:str;title:str;summary:str='';severity:Literal['low',_B,'high','critical']=_B;status:Literal[_C,'confirmed']=_C;related_files:list[str]=Field(default_factory=list);related_symbols:list[SymbolRef]=Field(default_factory=list);root_cause_hypothesis:str='';evidence_ids:list[str]=Field(default_factory=list);reproduction_hint:str|_A=_A;confidence:float=.5;created_at:str|_A=_A