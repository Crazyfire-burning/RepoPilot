'运行日志：控制台日志 + 结构化 JSONL 事件流。'
from __future__ import annotations
_C='events.jsonl'
_B='repo_pilot'
_A='utf-8'
import json,logging,threading
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from pydantic import BaseModel
from repo_pilot.config import get_settings
_LOGGERS:dict[str,logging.Logger]={}
_LOG_LOCK=threading.Lock()
_CONSOLE_FORMAT='%(asctime)s | %(levelname)-7s | %(name)s | %(message)s'
def _configure_root()->None:
	root=logging.getLogger(_B)
	if root.handlers:return
	with _LOG_LOCK:
		if root.handlers:return
		root.setLevel(logging.INFO);formatter=logging.Formatter(_CONSOLE_FORMAT,datefmt='%H:%M:%S');console=logging.StreamHandler();console.setFormatter(formatter);root.addHandler(console)
		try:settings=get_settings();log_path=settings.logs_dir/'repopilot.log';file_handler=logging.FileHandler(log_path,encoding=_A);file_handler.setFormatter(formatter);root.addHandler(file_handler)
		except Exception:root.warning('无法初始化文件日志')
def get_logger(name:str)->logging.Logger:
	_configure_root();logger_name=name if name.startswith(_B)else f"repo_pilot.{name}"
	if logger_name not in _LOGGERS:_LOGGERS[logger_name]=logging.getLogger(logger_name)
	return _LOGGERS[logger_name]
def utc_now()->str:return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
def jsonable(value:Any)->Any:
	'把 Pydantic 模型 / Path / dataclass 等转换为可 JSON 序列化的结构。'
	if isinstance(value,BaseModel):return value.model_dump(mode='json')
	if isinstance(value,Path):return value.as_posix()
	if isinstance(value,dict):return{str(k):jsonable(v)for(k,v)in value.items()}
	if isinstance(value,(list,tuple,set)):return[jsonable(item)for item in value]
	if isinstance(value,(str,int,float,bool))or value is None:return value
	return repr(value)
class EventLogger:
	'把一次 Run 的事件追加到 ``events.jsonl``。\n\n    同时提供内存副本，方便 Streamlit 在一次请求内展示。\n    '
	def __init__(self,run_dir:Path,*,mirror_to_console:bool=True)->None:self.run_dir=Path(run_dir);self.run_dir.mkdir(parents=True,exist_ok=True);self.path=self.run_dir/_C;self._lock=threading.Lock();(self._events):list[dict[str,Any]]=[];self._logger=get_logger('run');self.mirror_to_console=mirror_to_console
	def log(self,event_type:str,message:str='',**payload:Any)->dict[str,Any]:
		record={'ts':utc_now(),'type':event_type,'message':message,'payload':jsonable(payload)}
		with self._lock:
			self._events.append(record)
			with self.path.open('a',encoding=_A)as handle:handle.write(json.dumps(record,ensure_ascii=False)+'\n')
		if self.mirror_to_console:self._logger.info('%s | %s',event_type,message)
		return record
	def start(self,name:str,**payload:Any)->dict[str,Any]:return self.log('step_start',name,**payload)
	def finish(self,name:str,**payload:Any)->dict[str,Any]:return self.log('step_finish',name,**payload)
	def tool_call(self,tool:str,args:dict[str,Any],*,source:str='local')->dict[str,Any]:return self.log('tool_call',tool,tool=tool,args=jsonable(args),source=source)
	def tool_result(self,tool:str,result:dict[str,Any],*,source:str='local')->dict[str,Any]:return self.log('tool_result',tool,tool=tool,ok=result.get('ok'),source=source,summary=_summarize_tool_result(result))
	def error(self,message:str,**payload:Any)->dict[str,Any]:return self.log('error',message,**payload)
	@property
	def events(self)->list[dict[str,Any]]:
		with self._lock:return list(self._events)
	@staticmethod
	def read(run_dir:Path)->list[dict[str,Any]]:
		path=Path(run_dir)/_C
		if not path.exists():return[]
		records:list[dict[str,Any]]=[]
		for line in path.read_text(encoding=_A).splitlines():
			line=line.strip()
			if not line:continue
			try:records.append(json.loads(line))
			except json.JSONDecodeError:continue
		return records
def _summarize_tool_result(result:dict[str,Any])->dict[str,Any]:
	'工具结果可能很大，事件流只记录摘要。';A='items';summary:dict[str,Any]={'ok':result.get('ok')}
	for key in('error','count','path','project_id','warning'):
		if key in result:summary[key]=result[key]
	items=result.get(A)
	if isinstance(items,list):summary[A]=len(items)
	text=result.get('content')or result.get('text')
	if isinstance(text,str):summary['chars']=len(text)
	return summary
RunLogger=EventLogger