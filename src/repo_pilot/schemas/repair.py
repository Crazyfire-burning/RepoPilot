'Schema：修复方案、Patch、审批、命令登记。'
from __future__ import annotations
_C='pending'
_B='modify'
_A=None
from typing import Any,Literal
from pydantic import BaseModel,Field
class ValidationCommand(BaseModel):'项目登记的可执行命令（白名单机制的唯一入口）。';command_id:str;label:str;argv:list[str];cwd:str='.';kind:Literal['test','lint','typecheck','compile','smoke']='test';timeout:int=120;source:Literal['auto','user']='auto';enabled:bool=True;description:str=''
class CommandResult(BaseModel):command_id:str;label:str;argv:list[str];cwd:str='.';exit_code:int|_A=_A;duration_ms:int=0;status:Literal['passed','failed','timeout','error','skipped']='error';stdout_tail:str='';stderr_tail:str='';started_at:str|_A=_A;error:str|_A=_A
class FileChange(BaseModel):path:str;operation:Literal[_B,'create','delete']=_B;original_sha256:str|_A=_A;new_sha256:str|_A=_A;additions:int=0;deletions:int=0;explanation:str=''
class RepairPlan(BaseModel):plan_id:str;run_id:str;issue_id:str;version:int=1;root_cause:str='';approach:str='';changes:list[FileChange]=Field(default_factory=list);diff:str='';patch_hash:str='';risks:list[str]=Field(default_factory=list);test_plan:list[str]=Field(default_factory=list);rollback_plan:str='重置工作副本到任务基线';confidence:float=.6;rationale:str='';rule_id:str|_A=_A;created_at:str|_A=_A;applied:bool=False;metadata:dict[str,Any]=Field(default_factory=dict)
class ApprovalRecord(BaseModel):run_id:str;patch_id:str;patch_hash:str;status:Literal[_C,'approved','rejected','revision_requested','applied','stale']=_C;requested_at:str;decided_at:str|_A=_A;comment:str|_A=_A;target_hashes:dict[str,str]=Field(default_factory=dict);decided_by:str='local-user';apply_error:str|_A=_A
class PatchApplication(BaseModel):application_id:str;run_id:str;patch_id:str;patch_hash:str;applied_at:str;files:list[str]=Field(default_factory=list);backup_dir:str|_A=_A;result_hashes:dict[str,str]=Field(default_factory=dict);idempotent_skip:bool=False