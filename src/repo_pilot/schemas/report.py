'Schema：最终报告。'
from __future__ import annotations
_C='understood'
_B='understand'
_A=None
from typing import Any,Literal
from pydantic import BaseModel,Field
class FinalReport(BaseModel):run_id:str;project_id:str;project_name:str='';task_type:Literal[_B,'bug_fix']=_B;outcome:Literal[_C,'verified','applied_unverified','rejected','validation_failed','review_rejected','review_failed','failed','awaiting_approval']=_C;status:str='completed';request:str='';summary:str='';answer:str='';issue:dict[str,Any]|_A=_A;repair_plan:dict[str,Any]|_A=_A;approval:dict[str,Any]|_A=_A;application:dict[str,Any]|_A=_A;validation:dict[str,Any]|_A=_A;evidence:list[dict[str,Any]]=Field(default_factory=list);entrypoints:list[dict[str,Any]]=Field(default_factory=list);tool_trace:list[dict[str,Any]]=Field(default_factory=list);notes:list[str]=Field(default_factory=list);limitations:list[str]=Field(default_factory=list);mode:str='offline';generated_at:str=''