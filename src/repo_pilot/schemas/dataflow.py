"""Python 调用点与数据流事实。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FunctionInfo(BaseModel):
    symbol_id: str
    name: str
    qualified_name: str
    class_name: str | None = None
    file_path: str
    start_line: int
    end_line: int
    parameters: list[str] = Field(default_factory=list)
    positional_parameters: list[str] = Field(default_factory=list)
    keyword_only_parameters: list[str] = Field(default_factory=list)
    signature: str = ""
    return_type: str | None = None


class CallSiteRecord(BaseModel):
    caller_id: str
    callee_name: str
    callee_id: str | None = None
    file_path: str
    line: int
    call_expression: str
    arguments: list[dict[str, Any]] = Field(default_factory=list)
    assigned_to: str | None = None
    resolution: str = "unresolved"
    candidates: list[str] = Field(default_factory=list)
    evidence: str = ""


class DataFlowFact(BaseModel):
    fact_id: str
    symbol_id: str
    variable_name: str
    fact_kind: str
    file_path: str
    line: int
    expression: str | None = None
    depends_on: list[str] = Field(default_factory=list)
    resolution: str = "resolved"
    resolution_note: str = ""


class PythonAnalysis(BaseModel):
    functions: list[FunctionInfo] = Field(default_factory=list)
    calls: list[CallSiteRecord] = Field(default_factory=list)
    facts: list[DataFlowFact] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
