'LangGraph 共享状态。'
from __future__ import annotations
_A=None
from typing import Any,TypedDict
class RepoPilotState(TypedDict,total=False):project_id:str;run_id:str;user_request:str;task_type:str;plan:list[dict[str,Any]];project_name:str;project_summary:dict[str,Any];mode:str;use_mcp:bool;max_repair_rounds:int;max_revisions:int;evidence:list[dict[str,Any]];issues:list[dict[str,Any]];issue:dict[str,Any]|_A;tool_trace:list[dict[str,Any]];notes:list[str];answer:str;repair_plan:dict[str,Any]|_A;patch_id:str|_A;patch_path:str|_A;patch_hash:str|_A;approval_status:str;approval_comment:str|_A;application:dict[str,Any]|_A;validation_reports:list[dict[str,Any]];validation_failure:dict[str,Any]|_A;retry_count:int;revision_count:int;attempted_rules:list[str];final_report:dict[str,Any]|_A;error:str|_A