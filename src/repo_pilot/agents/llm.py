'LLM 接入：OpenAI 兼容 Chat Completions + 工具调用。\n\n不引入额外 SDK：直接用 urllib 调用，减少依赖面。\n未配置 API Key 时返回不可用客户端，Agent 自动切换到离线确定性模式。\n'
from __future__ import annotations
_C='offline'
_B=False
_A=None
import json,urllib.error,urllib.request
from dataclasses import dataclass,field
from typing import Any
from repo_pilot.config import Settings,get_settings
from repo_pilot.utils.logging import get_logger
logger=get_logger('llm')
class LLMError(Exception):0
@dataclass
class ToolCall:call_id:str;name:str;arguments:dict[str,Any]
@dataclass
class LLMResponse:content:str='';tool_calls:list[ToolCall]=field(default_factory=list);finish_reason:str='stop';raw:dict[str,Any]=field(default_factory=dict)
class LLMClient:
	available:bool=_B;model:str=_C
	def chat(self,messages:list[dict[str,Any]],*,tools:list[dict[str,Any]]|_A=_A,temperature:float=.2,max_tokens:int=2000)->LLMResponse:raise LLMError('LLM 未配置')
class NullLLMClient(LLMClient):available=_B;model=_C
class OpenAICompatibleClient(LLMClient):
	available=True
	def __init__(self,settings:Settings)->_A:self.settings=settings;self.model=settings.llm_model;self.base_url=settings.llm_base_url.rstrip('/');self.api_key=settings.llm_api_key;self.timeout=settings.llm_timeout
	def chat(self,messages:list[dict[str,Any]],*,tools:list[dict[str,Any]]|_A=_A,temperature:float=.2,max_tokens:int=2000)->LLMResponse:
		C='replace';B='application/json';A='utf-8';body:dict[str,Any]={'model':self.model,'messages':messages,'temperature':temperature,'max_tokens':max_tokens,'stream':_B}
		if tools:body['tools']=tools;body['tool_choice']='auto'
		payload=json.dumps(body,ensure_ascii=_B).encode(A);request=urllib.request.Request(f"{self.base_url}/chat/completions",data=payload,headers={'Content-Type':B,'Authorization':f"Bearer {self.api_key}",'Accept':B},method='POST')
		try:
			with urllib.request.urlopen(request,timeout=self.timeout)as response:data=json.loads(response.read().decode(A,errors=C))
		except urllib.error.HTTPError as exc:
			detail=''
			try:detail=exc.read().decode(A,errors=C)[:1000]
			except Exception:0
			raise LLMError(f"模型接口返回 HTTP {exc.code}：{detail or exc.reason}")from exc
		except urllib.error.URLError as exc:raise LLMError(f"无法连接模型接口：{exc.reason}")from exc
		except TimeoutError as exc:raise LLMError(f"模型接口超时（{self.timeout}s）")from exc
		except json.JSONDecodeError as exc:raise LLMError('模型接口返回内容不是合法 JSON')from exc
		choices=data.get('choices')or[]
		if not choices:raise LLMError(f"模型接口未返回 choices：{str(data)[:500]}")
		message=choices[0].get('message')or{};content=message.get('content')or'';calls:list[ToolCall]=[]
		for(index,call)in enumerate(message.get('tool_calls')or[]):
			function=call.get('function')or{};arguments_raw=function.get('arguments')or'{}'
			if isinstance(arguments_raw,dict):arguments=arguments_raw
			else:
				try:arguments=json.loads(arguments_raw)
				except json.JSONDecodeError:arguments={};logger.warning('工具参数不是合法 JSON：%s',arguments_raw[:200])
			calls.append(ToolCall(call_id=call.get('id')or f"call_{index}",name=function.get('name')or'',arguments=arguments if isinstance(arguments,dict)else{}))
		return LLMResponse(content=content,tool_calls=calls,finish_reason=choices[0].get('finish_reason')or'stop',raw=data)
def build_llm(settings:Settings|_A=_A)->LLMClient:
	settings=settings or get_settings()
	if not settings.llm_enabled:return NullLLMClient()
	return OpenAICompatibleClient(settings)
def compact_json(data:Any,*,limit:int=6000)->str:
	text=json.dumps(data,ensure_ascii=_B,default=str)
	if len(text)>limit:text=text[:limit]+'…'
	return text