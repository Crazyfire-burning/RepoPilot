'Supervisor：任务分类与计划。'
from __future__ import annotations
_B='exception'
_A='bug_fix'
import re
from typing import Any
BUG_KEYWORDS='bug','error',_B,'traceback','fix','broken','crash','fails','failing','failure','incorrect','wrong','issue','regression','indexerror','typeerror','attributeerror','keyerror','valueerror','nullpointer','修复','报错','错误','异常','失败','崩溃','不工作','无法','缺陷','问题','定位原因','为什么','不对'
UNDERSTAND_KEYWORDS='理解','解释','结构','模块','架构','入口','调用','流程','依赖','有哪些','作用','定义','在哪里','哪些文件','介绍','概述','overview','explain','structure','module','architecture','entry','flow','dependency','where','defined','summary'
class Supervisor:
	def classify(self,request:str,preferred:str='auto')->str:
		A='understand'
		if preferred in{A,_A}:return preferred
		text=(request or'').lower();bug_hits=[keyword for keyword in BUG_KEYWORDS if keyword.lower()in text];understand_hits=[keyword for keyword in UNDERSTAND_KEYWORDS if keyword.lower()in text]
		if bug_hits and not understand_hits:return _A
		if bug_hits and understand_hits:strong=any(keyword in text for keyword in('修复','报错','崩溃','失败','异常','bug','error',_B));return _A if strong else A
		return A
	def build_plan(self,task_type:str,request:str)->list[dict[str,Any]]:
		E='CodeAgent';D='Supervisor';C='action';B='agent';A='step'
		if task_type==_A:return[{A:1,B:D,C:'识别为 Bug 修复任务并加载项目清单'},{A:2,B:E,C:'检索相关代码并收集证据，输出 CodeIssue'},{A:3,B:'RepairAgent',C:'分析根因并生成修复方案与 Patch'},{A:4,B:'User',C:'审批 Patch（未批准绝不修改工作副本）'},{A:5,B:'TestAgent',C:'应用后独立执行测试与回归检查'},{A:6,B:D,C:'汇总最终报告，必要时有限次反馈重试'}]
		return[{A:1,B:D,C:'识别为项目理解任务并加载项目清单'},{A:2,B:E,C:'检索文件、符号、依赖与入口'},{A:3,B:D,C:'汇总带证据的项目理解报告'}]
def request_keywords(request:str,limit:int=10)->list[str]:
	tokens=re.findall('[A-Za-z_][\\w]{2,}',request or'');seen:list[str]=[]
	for token in tokens:
		if token not in seen:seen.append(token)
	return seen[:limit]