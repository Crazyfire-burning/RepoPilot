'Schema：项目、文件、符号、索引、入口、运行记录。'
from __future__ import annotations
_J='understand'
_I='warning'
_H='external'
_G='internal'
_F='import'
_E='created'
_D='error'
_C='ready'
_B='unresolved'
_A=None
from typing import Any,Literal
from pydantic import BaseModel,Field
from repo_pilot.schemas.repair import ValidationCommand
ProjectStatus=Literal['importing',_C,'indexing',_D]
RunStatus=Literal[_E,'running','awaiting_approval','applied','validated','rejected','failed','completed','cancelled']
class ProjectMetadata(BaseModel):project_id:str;name:str;status:ProjectStatus=_C;created_at:str;updated_at:str;source_type:Literal['local','upload','demo']='local';original_path:str|_A=_A;file_count:int=0;total_bytes:int=0;language_stats:dict[str,int]=Field(default_factory=dict);validation_commands:list[ValidationCommand]=Field(default_factory=list);warnings:list[str]=Field(default_factory=list);import_errors:list[str]=Field(default_factory=list);index_status:Literal['none','building',_C,_D]='none';indexed_at:str|_A=_A
class FileRecord(BaseModel):path:str;language:str;size_bytes:int;lines:int;sha256:str;encoding:str='utf-8';is_binary:bool=False;indexed:bool=True;note:str|_A=_A
class SymbolRecord(BaseModel):symbol_id:str;name:str;kind:str;language:str;file_path:str;start_line:int;end_line:int;qualified_name:str='';parent_symbol:str|_A=_A;signature:str|_A=_A;docstring:str|_A=_A;is_entrypoint:bool=False;exported:bool|_A=_A
class ImportRecord(BaseModel):source_file:str;raw:str;module:str;names:list[str]=Field(default_factory=list);kind:Literal[_F,'include','require','export']=_F;line:int=1;resolved_path:str|_A=_A;resolution:Literal[_G,_H,_B,'relative']=_B;evidence:str=''
class RelationRecord(BaseModel):from_path:str;to_path:str|_A;kind:Literal['imports','includes','contains','exports','calls'];name:str='';line:int=1;resolution:Literal[_G,_H,_B]=_B
class DiagnosticRecord(BaseModel):
	path:str;severity:Literal['info',_I,_D]=_I;message:str;line:int|_A=_A;source:str='parser'
	def to_line(self)->str:location=f"{self.path}:{self.line}"if self.line else self.path;return f"[{self.severity}] {location} {self.message}"
class EntryPoint(BaseModel):path:str;kind:str;name:str;line:int|_A=_A;rule:str='';confidence:float=.8;description:str=''
class DirectoryNode(BaseModel):name:str;path:str;language:str='unknown';file_count:int=0;children:list['DirectoryNode']=Field(default_factory=list)
class ProjectSummary(BaseModel):project_id:str;name:str;file_count:int=0;code_file_count:int=0;total_lines:int=0;total_bytes:int=0;symbol_count:int=0;import_count:int=0;languages:dict[str,int]=Field(default_factory=dict);language_lines:dict[str,int]=Field(default_factory=dict);top_level_dirs:list[str]=Field(default_factory=list);entrypoints:list[EntryPoint]=Field(default_factory=list);diagnostics_count:int=0;indexed_at:str|_A=_A;test_commands:list[ValidationCommand]=Field(default_factory=list);warnings:list[str]=Field(default_factory=list);notes:list[str]=Field(default_factory=list)
class IndexManifest(BaseModel):project_id:str;indexed_at:str;cache_token:str='';file_count:int=0;indexed_file_count:int=0;symbol_count:int=0;import_count:int=0;relation_count:int=0;diagnostic_count:int=0;languages:dict[str,int]=Field(default_factory=dict);entrypoints:list[EntryPoint]=Field(default_factory=list);test_commands:list[ValidationCommand]=Field(default_factory=list);warnings:list[str]=Field(default_factory=list);version:str='1'
class RunRecord(BaseModel):run_id:str;project_id:str;user_request:str;task_type:Literal[_J,'bug_fix']=_J;status:RunStatus=_E;plan:list[dict[str,Any]]=Field(default_factory=list);created_at:str;updated_at:str;approval_status:str|_A=_A;patch_id:str|_A=_A;patch_path:str|_A=_A;repair_round:int=0;max_repair_rounds:int=2;mode:str='offline';error:str|_A=_A;final_report_path:str|_A=_A
DirectoryNode.model_rebuild()