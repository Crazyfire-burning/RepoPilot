'CodeAgent：检索代码、收集证据、输出项目理解报告或 Bug 诊断。'
from __future__ import annotations
_W='module'
_V='hypothesis'
_U='issue-'
_T='offline'
_S='get_entrypoints'
_R='get_dependencies'
_Q='find_symbol'
_P='search_code'
_O='list_files'
_N='function'
_M='bug_fix'
_L='summary'
_K='confidence'
_J='read_file'
_I='get_project_summary'
_H='count'
_G='name'
_F=False
_E='medium'
_D='content'
_C='path'
_B='items'
_A=None
import json,re
from dataclasses import dataclass,field
from typing import Any
from repo_pilot.agents.common import ToolSession,extract_identifiers,file_hints
from repo_pilot.agents.llm import LLMClient,LLMError,build_llm,compact_json
from repo_pilot.config import Settings,get_settings
from repo_pilot.language.registry import display_name
from repo_pilot.schemas.issue import CodeIssue,Evidence,SymbolRef
from repo_pilot.tools.registry import ToolContext,ToolRegistry
from repo_pilot.utils.hashing import new_id
from repo_pilot.utils.logging import get_logger,utc_now
logger=get_logger('agent.code')
READ_TOOLS={_I,_O,_J,_P,_Q,'get_symbol_context',_R,_S}
_SEVERITIES={'low',_E,'high','critical'}
@dataclass
class CodeAgentOutput:
	answer:str;issue:CodeIssue|_A=_A;evidence:list[Evidence]=field(default_factory=list);tool_trace:list[dict[str,Any]]=field(default_factory=list);notes:list[str]=field(default_factory=list);mode:str=_T;confidence:float=.6
	def to_dict(self)->dict[str,Any]:A='json';return{'answer':self.answer,'issue':self.issue.model_dump(mode=A)if self.issue else _A,'evidence':[item.model_dump(mode=A)for item in self.evidence],'tool_trace':self.tool_trace,'notes':self.notes,'mode':self.mode,_K:self.confidence}
class CodeAgent:
	def __init__(self,settings:Settings|_A=_A,llm:LLMClient|_A=_A)->_A:self.settings=settings or get_settings();self.llm=llm or build_llm(self.settings)
	def run(self,context:ToolContext,request:str,task_type:str,*,registry:ToolRegistry|_A=_A)->CodeAgentOutput:
		registry=registry or ToolRegistry(context).register_defaults();session=ToolSession(registry,source=context.tool_source);notes:list[str]=[]
		if self.llm.available:
			try:return self._run_llm(context,request,task_type,session,notes)
			except LLMError as exc:notes.append(f"LLM 调用失败，已回退到离线确定性分析：{exc}");logger.warning('LLM 调用失败：%s',exc)
			except Exception as exc:notes.append(f"LLM 分析异常，已回退到离线模式：{type(exc).__name__}: {exc}");logger.exception('CodeAgent LLM 异常')
		return self._run_offline(context,request,task_type,session,notes)
	def _run_offline(self,context:ToolContext,request:str,task_type:str,session:ToolSession,notes:list[str])->CodeAgentOutput:
		B='end_line';A='relative_path';notes.append('当前为离线确定性模式：基于工具检索与索引事实生成结论，不调用远程模型。');summary_result=session.call(_I);summary=summary_result.get(_L)or{};entry_result=session.call(_S);listing=session.call(_O,{'relative_dir':'','recursive':_F});identifiers=extract_identifiers(request,limit=8);hints=file_hints(request);symbol_matches:dict[str,list[dict[str,Any]]]={};search_hits:dict[str,list[dict[str,Any]]]={}
		for identifier in identifiers[:6]:
			result=session.call(_Q,{'symbol_name':identifier,'limit':8});items=result.get(_B)if result.get('ok')else[]
			if items:symbol_matches[identifier]=items;continue
			search=session.call(_P,{'query':identifier,'max_results':6,'context_lines':1})
			if search.get(_B):search_hits[identifier]=search[_B]
		for hint in hints[:2]:
			match=next((record for record in context.bundle.files if record.path.endswith('/'+hint)or record.path==hint),_A)
			if match:session.call(_J,{A:match.path,B:200})
		dependencies=session.call(_R,{});readme_path=self._find_readme(context);readme=_A
		if readme_path:
			result=session.call(_J,{A:readme_path,B:120})
			if result.get('ok'):readme=(result.get(_D)or'')[:5000]
		evidence=session.build_evidence();mode=_T
		if task_type==_M:issue=self._build_issue(context,request,evidence,identifiers,notes);answer=self._compose_bug_answer(issue,evidence,context,request);confidence=issue.confidence
		else:answer=self._compose_understanding(context,request,summary,entry_result,listing,identifiers,symbol_matches,search_hits,dependencies,readme,evidence);issue=_A;confidence=.75
		for warning in summary.get('warnings')or[]:
			if warning not in notes:notes.append(f"索引警告：{warning}")
		return CodeAgentOutput(answer=answer,issue=issue,evidence=evidence,tool_trace=session.trace,notes=notes,mode=mode,confidence=confidence)
	def _find_readme(self,context:ToolContext)->str|_A:candidates=[record.path for record in context.bundle.files if record.path.lower()in{'readme.md','readme.rst','readme.txt','readme'}or record.path.lower().endswith('/readme.md')];return sorted(candidates,key=len)[0]if candidates else _A
	def _run_llm(self,context:ToolContext,request:str,task_type:str,session:ToolSession,notes:list[str])->CodeAgentOutput:
		A='role';summary=session.call(_I).get(_L)or{};tools=[spec.to_openai_schema()for spec in(session.registry.get(name)for name in session.registry.names)if spec is not _A and spec.permission=='read'and spec.name in READ_TOOLS];system=self._system_prompt(context,summary,task_type);messages:list[dict[str,Any]]=[{A:'system',_D:system},{A:'user',_D:f"用户任务：{request}"}];final_content=''
		for step in range(max(2,self.settings.max_tool_steps)):
			response=self.llm.chat(messages,tools=tools,temperature=.1,max_tokens=2200)
			if response.tool_calls:
				assistant_message:dict[str,Any]={A:'assistant',_D:response.content or'','tool_calls':[{'id':call.call_id,'type':_N,_N:{_G:call.name,'arguments':json.dumps(call.arguments,ensure_ascii=_F)}}for call in response.tool_calls]};messages.append(assistant_message)
				for call in response.tool_calls:
					if call.name not in READ_TOOLS:result={'ok':_F,'error':f"工具 {call.name} 不允许 CodeAgent 调用"}
					else:result=session.call(call.name,call.arguments)
					messages.append({A:'tool','tool_call_id':call.call_id,_D:compact_json(result,limit=7000)})
				continue
			final_content=response.content or'';break
		evidence=session.build_evidence()
		if task_type==_M:issue=self._parse_llm_issue(final_content,context,evidence,request,notes);answer=final_content or self._compose_bug_answer(issue,evidence,context,request);confidence=issue.confidence
		else:answer=final_content or'模型未返回内容，已保留工具检索证据。';issue=_A;confidence=.75
		notes.append(f"已调用模型 {self.llm.model} 完成分析；工具调用 {len(session.trace)} 次。");return CodeAgentOutput(answer=answer,issue=issue,evidence=evidence,tool_trace=session.trace,notes=notes,mode='llm',confidence=confidence)
	def _system_prompt(self,context:ToolContext,summary:dict[str,Any],task_type:str)->str:
		task_desc='项目理解：解释项目结构、模块、符号、依赖、入口和执行流程。'if task_type=='understand'else'Bug 诊断：定位相关代码、收集证据、给出问题假设（不要直接给修复补丁）。';json_hint=''
		if task_type==_M:json_hint='\n完成检索后，最后一条回复必须是 JSON（不要 Markdown 代码块），字段：title, summary, severity(low/medium/high/critical), related_files(数组), root_cause_hypothesis, confidence(0~1), reproduction_hint。'
		return f"""你是 RepoPilot 的 CodeAgent，负责在真实代码仓库中检索与诊断。
硬性规则：
1. 只能依据工具返回的内容陈述事实，任何路径/行号/符号都必须来自工具或索引。
2. 无法确认的关系必须标注「推断」，不要编造调用关系或运行结果。
3. 不要尝试修改文件，不要建议执行任意 shell 命令。
4. 任务类型：{task_desc}
5. 项目概览（来自 get_project_summary）：{compact_json(summary,limit=3500)}
{json_hint}"""
	def _parse_llm_issue(self,content:str,context:ToolContext,evidence:list[Evidence],request:str,notes:list[str])->CodeIssue:
		data=_extract_json(content)
		if not isinstance(data,dict):notes.append('模型输出未能解析为结构化 CodeIssue，已根据工具证据生成诊断。');return self._build_issue(context,request,evidence,[],notes)
		related_files=[str(item)for item in data.get('related_files')or[]if isinstance(item,str)and any(record.path==item for record in context.bundle.files)]
		if not related_files:related_files=_files_from_evidence(evidence)
		severity=str(data.get('severity')or _E).lower();return CodeIssue(issue_id=new_id(_U),title=str(data.get('title')or request[:60]or'未命名问题'),summary=str(data.get(_L)or''),severity=severity if severity in _SEVERITIES else _E,status=_V,related_files=related_files[:10],related_symbols=self._symbols_in_files(context,related_files),root_cause_hypothesis=str(data.get('root_cause_hypothesis')or''),evidence_ids=[item.evidence_id for item in evidence][:20],reproduction_hint=str(data.get('reproduction_hint')or request),confidence=_clamp(data.get(_K),.5),created_at=utc_now())
	def _compose_understanding(self,context:ToolContext,request:str,summary:dict[str,Any],entry_result:dict[str,Any],listing:dict[str,Any],identifiers:list[str],symbol_matches:dict[str,list[dict[str,Any]]],search_hits:dict[str,list[dict[str,Any]]],dependencies:dict[str,Any],readme:str|_A,evidence:list[Evidence])->str:
		B='signature';A='line';name=summary.get(_G)or context.project_id;lines:list[str]=[];lines.append(f"# {name} 项目理解报告");lines.append('');lines.append(f"> 任务：{request}");lines.append(f"> 索引时间：{summary.get("indexed_at")or"未知"}；分析模式：离线确定性");lines.append('');lines.append('## 1. 项目总体说明');languages=summary.get('languages_display')or{display_name(key):value for(key,value)in(summary.get('languages')or{}).items()};language_text='、'.join(f"{key} {value} 个文件"for(key,value)in sorted(languages.items(),key=lambda item:-item[1]))or'未识别到编程语言文件';lines.append(f"- 文件总数 **{summary.get("file_count",0)}**，可识别代码文件 **{summary.get("code_file_count",0)}**，代码行约 **{summary.get("total_lines",0)}** 行。");lines.append(f"- 语言构成：{language_text}。")
		if readme:
			excerpt=_first_paragraph(readme)
			if excerpt:lines.append(f"- README 摘要：{excerpt}")
		lines.append('');lines.append('## 2. 目录与模块结构');lines.append('| 顶层目录/文件 | 文件数 |');lines.append('|---|---:|')
		for item in self._directory_rows(context):lines.append(f"| `{item[_C]}` | {item[_H]} |")
		lines.append('');lines.append('根目录条目：');root_items=[entry.get(_C)for entry in listing.get(_B)or[]if entry.get('type')in{'file','dir'}];lines.append(', '.join(f"`{path}`"for path in root_items[:30])or'（空目录）');lines.append('');lines.append('## 3. 主要类与函数（定义位置）');symbols=[symbol for symbol in context.bundle.symbols if symbol.kind in{'class','interface','struct','enum',_N}][:30]
		if symbols:
			lines.append('| 符号 | 类型 | 位置 | 签名 |');lines.append('|---|---|---|---|')
			for symbol in symbols:signature=(symbol.signature or'').replace('|','\\|')[:110];lines.append(f"| `{symbol.name}` | {symbol.kind} | `{symbol.file_path}:{symbol.start_line}` | `{signature}` |")
		else:lines.append('未提取到主要符号（可能语言暂不支持或项目为空）。')
		lines.append('');lines.append('## 4. 显式依赖关系');stats=dependencies.get('statistics')or{};lines.append(f"- import/include 共 **{stats.get("total",0)}** 条：内部解析 {stats.get("internal",0)}、外部依赖 {stats.get("external",0)}、未解析 {stats.get("unresolved",0)}。");top_modules=(dependencies.get(_B)or[])[:10]
		if top_modules and isinstance(top_modules[0],dict)and _H in top_modules[0]:lines.append('- 高频依赖模块：'+'、'.join(f"`{item[_W]}`×{item[_H]}"for item in top_modules))
		lines.append('');lines.append('## 5. 入口候选');entrypoints=(entry_result.get(_B)or[])[:12]
		if entrypoints:
			for item in entrypoints:line=f":{item.get(A)}"if item.get(A)else'';lines.append(f"- `{item.get(_C)}{line}` — {item.get("description")or item.get(_G)}（规则：{item.get("rule")}，置信度 {item.get(_K)}）")
		else:lines.append('- 未识别到明确入口，可能为库项目。')
		lines.append('');lines.append('## 6. 针对问题的定位')
		if not identifiers:lines.append('问题未包含可检索的标识符，以下为项目级结构说明。')
		found_any=_F
		for identifier in identifiers:
			matches=symbol_matches.get(identifier)or[];hits=search_hits.get(identifier)or[]
			if not matches and not hits:continue
			found_any=True;lines.append(f"### `{identifier}`")
			for item in matches:
				lines.append(f"- 定义：`{item.get(_C)}:{item.get("start_line")}` {item.get("kind")} `{item.get("qualified_name")or item.get(_G)}`")
				if item.get(B):lines.append(f"  - 签名：`{item[B][:160]}`")
			for item in hits[:5]:lines.append(f"- 命中：`{item.get(_C)}:{item.get(A)}` `{item.get("text","")[:140]}`")
		if not found_any:lines.append('- 未在索引中检索到与问题直接匹配的符号或代码片段；建议提供类名、函数名或文件名。')
		lines.append('');lines.append('## 7. 执行步骤 / 数据流（静态推断）');flow=self._infer_flow(context)
		if flow:lines.extend(f"- {item}"for item in flow);lines.append('');lines.append('> 以上顺序基于显式 import/include 关系推断，**不是**运行时调用链。')
		else:lines.append('- 缺少可用的内部依赖边，无法静态推断流程。')
		lines.append('');lines.append('## 8. 证据、置信度与未确认之处');lines.append(f"- 证据条目：{len(evidence)} 条（详见报告中的证据列表）。")
		for item in evidence[:8]:location=item.path+(f":{item.start_line}"if item.start_line else'');lines.append(f"  - `{location}` {item.description}")
		lines.append('- 置信度：项目结构/符号位置来自语法级索引（较高，约 0.8）；');lines.append('  模块执行顺序与数据传递为静态推断（约 0.5），需结合测试或运行验证。');lines.append('- 未确认：动态调用、反射、运行时依赖注入、宏展开未纳入第一版分析范围。');return'\n'.join(lines)
	def _compose_bug_answer(self,issue:CodeIssue,evidence:list[Evidence],context:ToolContext,request:str)->str:
		lines=[f"# Bug 诊断：{issue.title}",'',f"> 用户描述：{request}",'','## 相关代码']
		if issue.related_files:
			for path in issue.related_files[:10]:lines.append(f"- `{path}`")
		else:lines.append('- 未检索到直接相关文件（后续修复将基于仓库内常见错误模式进行候选分析）。')
		if issue.root_cause_hypothesis:lines.append('');lines.append('## 根因假设（待 RepairAgent 验证）');lines.append(issue.root_cause_hypothesis)
		if evidence:
			lines.append('');lines.append('## 证据')
			for item in evidence[:10]:location=item.path+(f":{item.start_line}"if item.start_line else'');lines.append(f"- `{location}` {item.description}：`{(item.snippet or"")[:140]}`")
		lines.append('');lines.append('## 状态');lines.append(f"- 诊断置信度：{issue.confidence:.2f}；状态：{issue.status}（假设，尚未修复）。");return'\n'.join(lines)
	def _build_issue(self,context:ToolContext,request:str,evidence:list[Evidence],identifiers:list[str],notes:list[str])->CodeIssue:
		related_files=_files_from_evidence(evidence);related_symbols=self._symbols_in_files(context,related_files)
		if related_files:hypothesis=f"检索证据集中在 {", ".join(related_files[:3])} 的 {", ".join(symbol.name for symbol in related_symbols[:3])or"相关代码段"} 附近；静态检索无法唯一确定根因，需由 RepairAgent 结合错误模式与测试结果验证。";confidence=.45
		else:hypothesis='未在仓库中检索到与描述直接匹配的代码；将基于常见错误模式做候选修复，需人工复核。';confidence=.3;notes.append('Bug 描述未命中任何代码证据，修复阶段将扩大扫描范围。')
		return CodeIssue(issue_id=new_id(_U),title=(request.strip().splitlines()[0]if request.strip()else'未命名 Bug')[:80],summary=f"命中 {len(evidence)} 条证据，涉及 {len(related_files)} 个文件。",severity=_E,status=_V,related_files=related_files[:10],related_symbols=related_symbols,root_cause_hypothesis=hypothesis,evidence_ids=[item.evidence_id for item in evidence][:20],reproduction_hint=request,confidence=confidence,created_at=utc_now())
	def _symbols_in_files(self,context:ToolContext,files:list[str])->list[SymbolRef]:
		refs:list[SymbolRef]=[]
		for symbol in context.bundle.symbols:
			if symbol.file_path in files and symbol.kind!=_W:refs.append(SymbolRef(name=symbol.name,kind=symbol.kind,path=symbol.file_path,start_line=symbol.start_line,end_line=symbol.end_line))
			if len(refs)>=12:break
		return refs
	def _directory_rows(self,context:ToolContext)->list[dict[str,Any]]:
		counts:dict[str,int]={}
		for record in context.bundle.files:key=record.path.split('/')[0]if'/'in record.path else'(根目录文件)';counts[key]=counts.get(key,0)+1
		rows=sorted(counts.items(),key=lambda item:(-item[1],item[0]));return[{_C:path,_H:count}for(path,count)in rows[:20]]
	def _infer_flow(self,context:ToolContext)->list[str]:
		graph=context.bundle.relation_index.relation_graph()
		if not graph:return[]
		entry_candidates=[entry.path for entry in context.bundle.entrypoints if entry.path in graph or entry.path in{record.path for record in context.bundle.files}];start=next((path for path in entry_candidates if path in graph),_A)
		if start is _A:start=max(graph.items(),key=lambda item:len(item[1]))[0]
		visited={start};frontier=[start];edges:list[str]=[]
		for depth in range(2):
			next_frontier:list[str]=[]
			for node in frontier:
				for target in graph.get(node,[])[:5]:
					if target in visited:continue
					edges.append(f"`{node}` → `{target}`（第 {depth+1} 层依赖）");visited.add(target);next_frontier.append(target)
					if len(edges)>=10:break
				if len(edges)>=10:break
			frontier=next_frontier
			if not frontier or len(edges)>=10:break
		if not edges:return[f"入口候选 `{start}` 未解析出内部依赖边。"]
		return[f"起点候选：`{start}`（来自入口识别或依赖中心度）",*edges]
def _files_from_evidence(evidence:list[Evidence])->list[str]:
	files:list[str]=[]
	for item in evidence:
		if item.path and item.path not in files:files.append(item.path)
	return files
def _extract_json(text:str)->Any:
	if not text:return
	cleaned=text.strip();cleaned=re.sub('^```(?:json)?\\s*|\\s*```$','',cleaned,flags=re.IGNORECASE|re.MULTILINE)
	try:return json.loads(cleaned)
	except json.JSONDecodeError:0
	start=cleaned.find('{');end=cleaned.rfind('}')
	if start!=-1 and end>start:
		try:return json.loads(cleaned[start:end+1])
		except json.JSONDecodeError:return
def _clamp(value:Any,default:float)->float:
	try:number=float(value)
	except(TypeError,ValueError):return default
	return max(.0,min(1.,number))
def _first_paragraph(text:str,limit:int=280)->str:
	for block in re.split('\\n\\s*\\n',text):
		cleaned=' '.join(line.strip()for line in block.splitlines()if line.strip());cleaned=re.sub('^#+\\s*','',cleaned)
		if cleaned and not cleaned.lower().startswith(('badge','![')):return cleaned[:limit]
	return''