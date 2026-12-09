'Schema：测试与验证报告。'
from __future__ import annotations
_C='failed'
_B='passed'
_A='skipped'
from typing import Literal
from pydantic import BaseModel,Field
from repo_pilot.schemas.repair import CommandResult
class ValidationCheck(BaseModel):name:str;status:Literal[_B,_C,'warning',_A]=_A;detail:str='';evidence:str=''
class ValidationReport(BaseModel):report_id:str;run_id:str;round:int=1;status:Literal[_B,_C,'error',_A]=_A;summary:str='';checks:list[ValidationCheck]=Field(default_factory=list);commands:list[CommandResult]=Field(default_factory=list);diff_summary:str='';generated_at:str='';retry_recommendation:bool=False;agent_notes:str=''