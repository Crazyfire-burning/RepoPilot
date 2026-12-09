'RepairAgent：根因分析、修复方案与 Patch 生成（不直接应用）。'
from __future__ import annotations
_D='python'
_C='mode'
_B='offline'
_A=None
import json,re
from dataclasses import dataclass,field
from pathlib import Path
from typing import Any
from repo_pilot.agents.common import ToolSession
from repo_pilot.agents.fix_rules import RULES,apply_rules
from repo_pilot.agents.llm import LLMClient,LLMError,build_llm,compact_json
from repo_pilot.config import Settings,get_settings
from repo_pilot.patching.engine import FileEdit,PatchError,build_plan,load_plan,write_plan
from repo_pilot.schemas.issue import CodeIssue,Evidence
from repo_pilot.schemas.repair import RepairPlan
from repo_pilot.tools.registry import ToolContext,ToolRegistry
from repo_pilot.utils.logging import get_logger
logger=get_logger('agent.repair')
_MAX_FILES=200
@dataclass
class RepairAgentOutput:
	plan:RepairPlan|_A=_A;notes:list[str]=field(default_factory=list);mode:str=_B;rule_id:str|_A=_A;error:str|_A=_A
	def to_dict(self)->dict[str,Any]:return{'plan':self.plan.model_dump(mode='json')if self.plan else _A,'notes':self.notes,_C:self.mode,'rule_id':self.rule_id,'error':self.error}
class RepairAgent:
	def __init__(self,settings:Settings|_A=_A,llm:LLMClient|_A=_A)->_A:self.settings=settings or get_settings();self.llm=llm or build_llm(self.settings)
	def run(self,context:ToolContext,issue:CodeIssue,evidence:list[Evidence],*,previous_failure:dict[str,Any]|_A=_A,attempted_rules:list[str]|_A=_A)->RepairAgentOutput:
		notes:list[str]=[];attempted_rules=list(attempted_rules or[])
		if self.llm.available:
			try:
				output=self._run_llm(context,issue,evidence,previous_failure,attempted_rules,notes)
				if output.plan is not _A:return output
				notes.extend(output.notes);notes.append('LLM 未能给出可应用的 Patch，回退到规则引擎。')
			except LLMError as exc:notes.append(f"LLM 调用失败，已回退到规则引擎：{exc}")
			except Exception as exc:logger.exception('RepairAgent LLM 异常');notes.append(f"LLM 分析异常，已回退到规则引擎：{type(exc).__name__}: {exc}")
		return self._run_offline(context,issue,evidence,previous_failure,attempted_rules,notes)
	def _run_offline(self,context:ToolContext,issue:CodeIssue,evidence:list[Evidence],previous_failure:dict[str,Any]|_A,attempted_rules:list[str],notes:list[str])->RepairAgentOutput:
		notes.append('RepairAgent 使用确定性规则库生成候选修复（离线模式）。');candidates=self._candidate_paths(context,issue,evidence);evidence_paths=set(issue.related_files)|{item.path for item in evidence if item.path}
		if not candidates:return RepairAgentOutput(notes=notes,mode=_B,error='未找到可修改的候选文件，无法生成 Patch。')
		for rel in candidates:
			record=next((item for item in context.bundle.files if item.path==rel),_A)
			if record is _A or record.is_binary or not record.indexed:continue
			try:text=context.working.read_text(rel)
			except(OSError,ValueError):continue
			match=apply_rules(text,record.language,excluded_rules=set(attempted_rules))
			if match is _A:continue
			if rel not in evidence_paths:notes.append(f"证据文件未命中修复规则，已扩大到仓库候选文件；在 `{rel}` 发现 {match.rule_id}。")
			try:plan=self._build_rule_plan(context,rel,match,issue,previous_failure)
			except PatchError as exc:notes.append(f"候选规则命中了 {rel}，但无法形成可应用 Patch：{exc}");continue
			notes.append(f"规则 {match.rule_id} 在 `{rel}:{match.line}` 命中：{match.description}")
			if previous_failure:notes.append('上一轮验证未通过，本轮已排除先前尝试过的规则：'+(', '.join(attempted_rules)or'无'))
			write_plan(Path(context.run_dir or''),plan);return RepairAgentOutput(plan=plan,notes=notes,mode=_B,rule_id=match.rule_id)
		return RepairAgentOutput(notes=notes,mode=_B,error='规则库未能在候选文件中找到可安全自动修复的模式。请人工修复，或配置 LLM 模式后重试。')
	def _build_rule_plan(self,context,rel:str,match,issue:CodeIssue,previous_failure)->RepairPlan:
		version=self._next_version(context);test_plan=self._test_plan(context);risks=[match.risk,'修复仅应用到 working/ 工作副本，source/ 保持原始只读基线。','需通过用户审批后才会应用 Patch。']
		if previous_failure:risks.append('这是验证失败后的重试方案，回归风险高于首轮。')
		edit=FileEdit(path=rel,new_content=match.new_content,explanation=f"{match.description}（命中 `{match.evidence}`，第 {match.line} 行）");plan=build_plan(context.working,run_id=context.run_id or'',issue_id=issue.issue_id,edits=[edit],root_cause=match.description,approach=f"将 `{rel}` 第 {match.line} 行附近的 `{match.evidence}` 修改为规则建议的安全写法；随后运行项目测试验证原问题与回归风险。",risks=risks,test_plan=test_plan,rationale=f"CodeAgent 证据指向 `{rel}`，规则 {match.rule_id} 在该文件命中。该修复是模式化候选，仍需测试验证。",rule_id=match.rule_id,version=version,confidence=.62);plan.metadata[_C]=_B;plan.metadata['matched_line']=match.line;plan.metadata['matched_evidence']=match.evidence;return plan
	def _candidate_paths(self,context:ToolContext,issue:CodeIssue,evidence:list[Evidence])->list[str]:
		ordered:list[str]=[]
		for path in issue.related_files:
			if path not in ordered:ordered.append(path)
		for item in evidence:
			if item.path and item.path not in ordered:ordered.append(item.path)
		coded={record.path:record for record in context.bundle.files if record.indexed and not record.is_binary and record.language!='unknown'};ordered=[path for path in ordered if path in coded]
		for path in sorted(coded,key=lambda item:(0 if coded[item].language==_D else 1,item)):
			if path not in ordered:ordered.append(path)
		return ordered[:_MAX_FILES]
	def _next_version(self,context:ToolContext)->int:
		if not context.run_dir:return 1
		path=Path(context.run_dir)/'repair_plan.json'
		if not path.exists():return 1
		try:return load_plan(path).version+1
		except(json.JSONDecodeError,ValueError):return 1
	def _test_plan(self,context:ToolContext)->list[str]:
		commands=[command for command in context.bundle.test_commands if command.enabled]
		if not commands:return['项目未登记测试命令：将执行可用的静态检查，若也没有则最终报告标记为未验证。']
		plan=[]
		for command in commands:plan.append(f"{command.label}：`{" ".join(command.argv)}`（超时 {command.timeout}s）")
		plan.append('对照 source/ 基线确认只修改了目标文件。');return plan
	def _run_llm(self,context:ToolContext,issue:CodeIssue,evidence:list[Evidence],previous_failure:dict[str,Any]|_A,attempted_rules:list[str],notes:list[str])->RepairAgentOutput:
		E='function';D='\n\n';C='content';B='role';A='llm';registry=ToolRegistry(context).register_defaults();session=ToolSession(registry,source=context.tool_source);files=self._context_files(context,issue,evidence);file_blocks=[]
		for rel in files:
			try:content=context.working.read_text(rel)
			except(OSError,ValueError):continue
			file_blocks.append(f"### FILE: {rel}\n```\n{content[:9000]}\n```")
		system='你是 RepoPilot 的 RepairAgent，负责给出最小、可审查的修复方案。\n硬性规则：\n1. 不要假设问题成立；先根据证据判断根因，证据不足时明确说明。\n2. 只输出 JSON，不要 Markdown 代码块。字段：root_cause, approach, edits（数组，每项 {path, new_content, explanation}）, risks（数组）, test_plan（数组）, confidence（0~1）。\n3. new_content 必须是修改后的**完整文件内容**，不要输出 diff。\n4. 只修改与问题直接相关的少量文件（最多 3 个），不要重构。\n5. 路径必须来自提供的文件列表。\n';user_parts=[f"## 问题\n{compact_json(issue.model_dump(mode="json"),limit=4000)}",'## 证据\n'+'\n'.join(f"- {item.path}:{item.start_line or 1} {item.description} :: {(item.snippet or"")[:300]}"for item in evidence[:15]),'## 相关文件内容\n'+D.join(file_blocks[:3])]
		if previous_failure:user_parts.append('## 上一轮失败信息\n'+compact_json(previous_failure,limit=5000))
		if attempted_rules:user_parts.append('## 已尝试但失败的规则\n'+', '.join(attempted_rules))
		messages:list[dict[str,Any]]=[{B:'system',C:system},{B:'user',C:D.join(user_parts)}];tools=[registry.get('read_file').to_openai_schema(),registry.get('find_symbol').to_openai_schema(),registry.get('search_code').to_openai_schema()];content=''
		for _ in range(3):
			response=self.llm.chat(messages,tools=tools,temperature=.1,max_tokens=3000)
			if not response.tool_calls:content=response.content or'';break
			messages.append({B:'assistant',C:response.content or'','tool_calls':[{'id':call.call_id,'type':E,E:{'name':call.name,'arguments':json.dumps(call.arguments,ensure_ascii=False)}}for call in response.tool_calls]})
			for call in response.tool_calls:result=session.call(call.name,call.arguments);messages.append({B:'tool','tool_call_id':call.call_id,C:compact_json(result,limit=6000)})
		data=_extract_json(content)
		if not isinstance(data,dict):return RepairAgentOutput(notes=[*notes,'RepairAgent 的模型输出不是合法 JSON。'],mode=A,error='模型输出无法解析。')
		edits_raw=data.get('edits')
		if not isinstance(edits_raw,list)or not edits_raw:return RepairAgentOutput(notes=[*notes,'模型没有给出 edits。'],mode=A,error='模型输出缺少 edits。')
		edits:list[FileEdit]=[];allowed={record.path for record in context.bundle.files if record.indexed and not record.is_binary}
		for item in edits_raw[:3]:
			if not isinstance(item,dict):continue
			path=str(item.get('path')or'');content_value=item.get('new_content')
			if path not in allowed or not isinstance(content_value,str):continue
			edits.append(FileEdit(path=path,new_content=content_value,explanation=str(item.get('explanation')or'')))
		if not edits:return RepairAgentOutput(notes=[*notes,'模型给出的 edits 未通过路径/内容校验。'],mode=A,error='模型 edits 非法。')
		try:plan=build_plan(context.working,run_id=context.run_id or'',issue_id=issue.issue_id,edits=edits,root_cause=str(data.get('root_cause')or''),approach=str(data.get('approach')or''),risks=[str(item)for item in data.get('risks')or[]],test_plan=[str(item)for item in data.get('test_plan')or[]]or self._test_plan(context),rationale='由 LLM RepairAgent 基于代码证据生成。',version=self._next_version(context),confidence=_clamp(data.get('confidence'),.65))
		except PatchError as exc:return RepairAgentOutput(notes=[*notes,f"模型方案无法形成 Patch：{exc}"],mode=A,error=str(exc))
		plan.metadata[_C]=A;write_plan(Path(context.run_dir or''),plan);notes.append('RepairAgent 已通过模型生成修复方案与 Patch。');return RepairAgentOutput(plan=plan,notes=notes,mode=A)
	def _context_files(self,context:ToolContext,issue:CodeIssue,evidence:list[Evidence])->list[str]:
		files:list[str]=[]
		for path in[*issue.related_files,*[item.path for item in evidence]]:
			if path and path not in files:files.append(path)
		allowed={record.path for record in context.bundle.files if record.indexed and not record.is_binary};files=[path for path in files if path in allowed]
		if not files:files=[record.path for record in context.bundle.files if record.language==_D and record.indexed][:5]
		return files[:5]
def _extract_json(text:str)->Any:
	if not text:return
	cleaned=re.sub('^```(?:json)?\\s*|\\s*```$','',text.strip(),flags=re.IGNORECASE|re.MULTILINE)
	try:return json.loads(cleaned)
	except json.JSONDecodeError:
		start,end=cleaned.find('{'),cleaned.rfind('}')
		if start!=-1 and end>start:
			try:return json.loads(cleaned[start:end+1])
			except json.JSONDecodeError:return
def _clamp(value:Any,default:float)->float:
	try:number=float(value)
	except(TypeError,ValueError):return default
	return max(.0,min(1.,number))