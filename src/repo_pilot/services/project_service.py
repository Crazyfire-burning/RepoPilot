'项目服务：导入、索引、浏览、测试命令登记。'
from __future__ import annotations
_H='language'
_G='name'
_F='dir'
_E='type'
_D='path'
_C='children'
_B='json'
_A=None
from pathlib import Path
from typing import Any,Iterable
from repo_pilot.config import Settings,get_settings
from repo_pilot.indexing.index_builder import build_index,build_project_summary,clear_index_cache,load_index
from repo_pilot.indexing.test_discovery import discover_test_commands,merge_validation_commands
from repo_pilot.schemas.project import ProjectMetadata
from repo_pilot.schemas.repair import ValidationCommand
from repo_pilot.utils.logging import get_logger
from repo_pilot.workspace.manager import ProjectNotFoundError,WorkspaceManager
from repo_pilot.workspace.metadata import read_project_metadata,update_project_metadata
logger=get_logger('project')
class ProjectService:
	def __init__(self,settings:Settings|_A=_A,manager:WorkspaceManager|_A=_A)->_A:self.settings=settings or get_settings();self.manager=manager or WorkspaceManager(self.settings)
	def import_local_directory(self,source_path:str,name:str|_A=_A)->dict[str,Any]:metadata=self.manager.import_local_directory(source_path,name);return self._after_import(metadata)
	def import_uploaded_directory(self,files:Iterable[object],name:str|_A=_A)->dict[str,Any]:metadata=self.manager.import_uploaded_directory(files,name);return self._after_import(metadata)
	def unique_project_name(self,name:str)->str:return self.manager.unique_project_name(name)
	def _after_import(self,metadata:dict[str,Any])->dict[str,Any]:
		project_id=metadata['project_id']
		try:build_index(project_id,self.settings);return self.get_project(project_id)
		except Exception as exc:
			logger.exception('导入后建立索引失败：%s',project_id)
			try:update_project_metadata(self.manager.get_project_root(project_id),index_status='error',warnings=[*metadata.get('warnings',[]),f"索引失败：{exc}"][:50])
			except Exception:0
			return self.get_project(project_id)
	def list_projects(self)->list[dict[str,Any]]:return self.manager.list_projects()
	def get_project(self,project_id:str)->dict[str,Any]:metadata=self.manager.get_project(project_id);root=self.manager.get_project_root(project_id);runs=self.manager.list_runs(project_id);metadata['run_count']=len(runs);metadata['latest_run']=runs[0]if runs else _A;metadata['has_index']=(root/'index'/'manifest.json').exists();return metadata
	def delete_project(self,project_id:str)->_A:clear_index_cache(project_id);self.manager.delete_project(project_id)
	def reset_working_copy(self,project_id:str)->dict[str,Any]:
		clear_index_cache(project_id);self.manager.reset_working_copy(project_id)
		try:build_index(project_id,self.settings)
		except Exception as exc:logger.warning('重置后重建索引失败：%s',exc)
		return self.get_project(project_id)
	def reindex(self,project_id:str)->dict[str,Any]:clear_index_cache(project_id);manifest=build_index(project_id,self.settings);return manifest.model_dump(mode=_B)
	def get_summary(self,project_id:str)->dict[str,Any]:
		root=self.manager.get_project_root(project_id);metadata=read_project_metadata(root)
		try:bundle=load_index(project_id,self.settings)
		except FileNotFoundError:build_index(project_id,self.settings);bundle=load_index(project_id,self.settings)
		return build_project_summary(project_id,bundle,metadata).model_dump(mode=_B)
	def get_file_tree(self,project_id:str,*,max_nodes:int=4000)->dict[str,Any]:
		B='size_bytes';A='/'
		try:bundle=load_index(project_id,self.settings)
		except FileNotFoundError:bundle=_A
		files=bundle.files if bundle else[];root:dict[str,Any]={_G:A,_D:'',_E:_F,_C:[]};index:dict[str,dict[str,Any]]={'':root};count=0
		for record in sorted(files,key=lambda item:item.path):
			parts=record.path.split(A);current=root
			for(depth,part)in enumerate(parts):
				path=A.join(parts[:depth+1]);is_file=depth==len(parts)-1;node=index.get(path)
				if node is _A:node={_G:part,_D:path,_E:'file'if is_file else _F,_H:record.language if is_file else'',B:record.size_bytes if is_file else 0,_C:[]};index[path]=node;current[_C].append(node)
				if is_file:node[_H]=record.language;node[B]=record.size_bytes
				current=node;count+=1
				if count>max_nodes:break
			if count>max_nodes:break
		_sort_tree(root);return{'tree':root,'truncated':count>max_nodes}
	def get_file_preview(self,project_id:str,relative_path:str)->dict[str,Any]:
		B='content';A='binary';access=self.manager.working_access(project_id)
		if access.is_binary(relative_path):return{_D:relative_path,A:True,B:'（二进制文件，不展示内容）'}
		content=access.preview(relative_path,max_chars=12000);return{_D:relative_path,A:False,B:content,_H:next((record.language for record in load_index(project_id,self.settings).files if record.path==relative_path),'unknown')}
	def get_validation_commands(self,project_id:str)->list[dict[str,Any]]:metadata=read_project_metadata(self.manager.get_project_root(project_id));return[command.model_dump(mode=_B)for command in metadata.validation_commands]
	def discover_validation_commands(self,project_id:str)->list[dict[str,Any]]:root=self.manager.get_working_dir(project_id);commands=discover_test_commands(root,self.settings);return[command.model_dump(mode=_B)for command in commands]
	def set_validation_commands(self,project_id:str,commands:list[dict[str,Any]])->list[dict[str,Any]]:
		parsed:list[ValidationCommand]=[]
		for item in commands:
			command=ValidationCommand.model_validate(item);command.source='user'
			if not command.argv:continue
			parsed.append(command)
		root=self.manager.get_project_root(project_id);update_project_metadata(root,validation_commands=parsed)
		try:build_index(project_id,self.settings)
		except Exception as exc:logger.warning('登记测试命令后重建索引失败：%s',exc)
		metadata=read_project_metadata(root);return[command.model_dump(mode=_B)for command in metadata.validation_commands]
	def refresh_test_commands(self,project_id:str)->list[dict[str,Any]]:
		root=self.manager.get_project_root(project_id);metadata=read_project_metadata(root);discovered=discover_test_commands(self.manager.get_working_dir(project_id),self.settings);merged=merge_validation_commands(metadata.validation_commands,discovered);update_project_metadata(root,validation_commands=merged)
		try:build_index(project_id,self.settings)
		except Exception as exc:logger.warning('刷新测试命令后重建索引失败：%s',exc)
		return[command.model_dump(mode=_B)for command in merged]
def _sort_tree(node:dict[str,Any])->_A:
	node[_C].sort(key=lambda item:(0 if item[_E]==_F else 1,item[_G].lower()))
	for child in node[_C]:
		if child[_E]==_F:_sort_tree(child)
