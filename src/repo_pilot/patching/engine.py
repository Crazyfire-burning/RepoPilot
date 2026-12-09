'Patch 生成与应用引擎。\n\n设计原则：\n- RepairAgent 只生成**文本 Patch**，不直接写工作副本；\n- 应用前校验 Patch hash、目标文件 hash、路径边界；\n- 先全部计算并验证，再备份、写入；任一环节失败即回滚；\n- 应用结果与计划中记录的新文件 hash 必须一致。\n'
from __future__ import annotations
_F='file_diffs'
_E='seconds'
_D='utf-8'
_C=True
_B='\n'
_A=None
import difflib,json,re,shutil
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
from repo_pilot.schemas.repair import FileChange,PatchApplication,RepairPlan
from repo_pilot.utils.hashing import hash_text,new_id,patch_hash
from repo_pilot.utils.logging import get_logger
from repo_pilot.utils.paths import normalize_rel_path,safe_join
from repo_pilot.workspace.file_access import FileAccess
logger=get_logger('patching')
_HUNK_RE=re.compile('^@@ -(\\d+)(?:,(\\d+))? \\+(\\d+)(?:,(\\d+))? @@')
class PatchError(Exception):'Patch 构建/应用失败。'
class StalePatchError(PatchError):'目标文件在 Patch 生成后发生变化，旧 Patch 不可应用。'
class PatchApplyError(PatchError):'Patch 无法应用到当前文件。'
@dataclass
class FileEdit:path:str;new_content:str;explanation:str=''
def normalize_text(text:str)->tuple[list[str],str,bool]:A='\r\n';newline=A if A in text else _B;trailing=text.endswith((_B,'\r'));return text.splitlines(),newline,trailing
def compose_text(lines:list[str],newline:str,trailing:bool)->str:
	if not lines:return''
	text=newline.join(lines)
	if trailing:text+=newline
	return text
def make_file_diff(rel_path:str,old_text:str,new_text:str)->tuple[str,int,int,str]:old_lines,newline,trailing=normalize_text(old_text);new_lines,_,_=normalize_text(new_text);diff_lines=list(difflib.unified_diff(old_lines,new_lines,fromfile=f"a/{rel_path}",tofile=f"b/{rel_path}",lineterm=_B,n=3));diff=''.join(line if line.endswith(_B)else line+_B for line in diff_lines);additions=sum(1 for line in diff_lines if line.startswith('+')and not line.startswith('+++'));deletions=sum(1 for line in diff_lines if line.startswith('-')and not line.startswith('---'));applied_text=compose_text(new_lines,newline,trailing);return diff,additions,deletions,applied_text
def build_plan(working:FileAccess,*,run_id:str,issue_id:str,edits:list[FileEdit],root_cause:str,approach:str,risks:list[str]|_A=_A,test_plan:list[str]|_A=_A,rationale:str='',rule_id:str|_A=_A,version:int=1,confidence:float=.6)->RepairPlan:
	if not edits:raise PatchError('修复方案没有包含任何文件修改')
	if len(edits)>10:raise PatchError('单个 Patch 修改文件过多（>10），请拆分为更小的修复')
	changes:list[FileChange]=[];file_diffs:dict[str,str]={};diff_chunks:list[str]=[];seen:set[str]=set()
	for edit in edits:
		rel=normalize_rel_path(edit.path)
		if rel in seen:raise PatchError(f"重复修改同一文件：{rel}")
		seen.add(rel)
		if not working.exists(rel):raise PatchError(f"目标文件不存在，第一版仅支持修改现有文件：{rel}")
		old_text=working.read_text(rel);diff,additions,deletions,applied_text=make_file_diff(rel,old_text,edit.new_content)
		if not diff:raise PatchError(f"文件内容未发生变化：{rel}")
		if applied_text==old_text:raise PatchError(f"修改后内容与原文一致（可能仅换行差异）：{rel}")
		changes.append(FileChange(path=rel,operation='modify',original_sha256=hash_text(old_text),new_sha256=hash_text(applied_text),additions=additions,deletions=deletions,explanation=edit.explanation));file_diffs[rel]=diff;diff_chunks.append(diff)
	combined_diff=_B.join(chunk if chunk.endswith(_B)else chunk+_B for chunk in diff_chunks);return RepairPlan(plan_id=new_id('patch-'),run_id=run_id,issue_id=issue_id,version=version,root_cause=root_cause,approach=approach,changes=changes,diff=combined_diff,patch_hash=patch_hash(combined_diff),risks=list(risks or[]),test_plan=list(test_plan or[]),confidence=confidence,rationale=rationale,rule_id=rule_id,created_at=datetime.now(timezone.utc).isoformat(timespec=_E),metadata={_F:file_diffs})
def write_plan(run_dir:Path,plan:RepairPlan)->Path:B=False;A='json';run_dir=Path(run_dir);run_dir.mkdir(parents=_C,exist_ok=_C);plan_path=run_dir/f"repair_plan.v{plan.version}.json";plan_path.write_text(json.dumps(plan.model_dump(mode=A),ensure_ascii=B,indent=2),encoding=_D);(run_dir/'repair_plan.json').write_text(json.dumps(plan.model_dump(mode=A),ensure_ascii=B,indent=2),encoding=_D);(run_dir/f"patch.v{plan.version}.diff").write_text(plan.diff,encoding=_D,newline='');(run_dir/'patch.diff').write_text(plan.diff,encoding=_D,newline='');return plan_path
def load_plan(path:Path)->RepairPlan:data=json.loads(Path(path).read_text(encoding=_D));return RepairPlan.model_validate(data)
def parse_hunks(diff_text:str)->list[tuple[int,int,int,list[tuple[str,str]]]]:
	hunks:list[tuple[int,int,int,list[tuple[str,str]]]]=[];current:tuple[int,int,int,list[tuple[str,str]]]|_A=_A
	for raw_line in diff_text.splitlines():
		if raw_line.startswith('--- ')or raw_line.startswith('+++ '):continue
		match=_HUNK_RE.match(raw_line)
		if match:old_start=int(match.group(1));old_count=int(match.group(2))if match.group(2)is not _A else 1;new_start=int(match.group(3));current=old_start,old_count,new_start,[];hunks.append(current);continue
		if current is _A:continue
		if raw_line.startswith('\\'):continue
		if not raw_line:current[3].append((' ',''));continue
		prefix=raw_line[0]
		if prefix in{' ','+','-'}:current[3].append((prefix,raw_line[1:]))
	return hunks
def apply_unified_diff(old_text:str,diff_text:str)->str:
	'把单文件 unified diff 应用到旧文本。';old_lines,newline,trailing=normalize_text(old_text);hunks=parse_hunks(diff_text)
	if not hunks:raise PatchApplyError('Patch 中没有可应用的 hunk')
	result:list[str]=[];cursor=0
	for(old_start,old_count,_new_start,body)in hunks:
		start=old_start-1 if old_count>0 else old_start
		if start<cursor:raise PatchApplyError(f"hunk 顺序异常：old_start={old_start}")
		if start>len(old_lines):raise PatchApplyError(f"hunk 起始行超出文件范围：{old_start}")
		result.extend(old_lines[cursor:start]);index=start
		for(prefix,content)in body:
			if prefix in{' ','-'}:
				if index>=len(old_lines)or old_lines[index]!=content:raise PatchApplyError(f"Patch 上下文不匹配：第 {index+1} 行期望 {content!r}，实际 {old_lines[index]if index<len(old_lines)else"<EOF>"!r}")
				if prefix==' ':result.append(content)
				index+=1
			else:result.append(content)
		cursor=index
	result.extend(old_lines[cursor:]);return compose_text(result,newline,trailing)
def apply_plan(working:FileAccess,plan:RepairPlan,*,backup_dir:Path)->PatchApplication:
	'校验并应用计划；返回应用记录。任何异常都不会留下半成品。'
	if patch_hash(plan.diff)!=plan.patch_hash:raise PatchApplyError('Patch 内容与记录 hash 不一致，拒绝应用')
	file_diffs=plan.metadata.get(_F)or{}
	if not isinstance(file_diffs,dict):raise PatchApplyError('Patch 缺少逐文件 diff 元数据')
	resolved:list[tuple[str,Path,str,str]]=[]
	for change in plan.changes:
		rel=normalize_rel_path(change.path);path=safe_join(working.root,rel,must_exist=_C);current_text=working.read_text(rel);current_hash=hash_text(current_text)
		if change.original_sha256 and current_hash!=change.original_sha256:raise StalePatchError(f"文件在 Patch 生成后已被修改：{rel}（目标文件 hash 已变化，请重新生成 Patch）")
		diff=file_diffs.get(rel)
		if not diff:raise PatchApplyError(f"缺少文件 diff：{rel}")
		new_text=apply_unified_diff(current_text,diff)
		if change.new_sha256 and hash_text(new_text)!=change.new_sha256:raise PatchApplyError(f"应用结果 hash 与计划不一致：{rel}")
		resolved.append((rel,path,current_text,new_text))
	backup_dir=Path(backup_dir);backup_dir.mkdir(parents=_C,exist_ok=_C);backups:list[tuple[Path,Path]]=[]
	for(rel,path,current_text,_)in resolved:target=safe_join(backup_dir,rel);target.parent.mkdir(parents=_C,exist_ok=_C);shutil.copy2(path,target);backups.append((path,target))
	written:list[Path]=[]
	try:
		for(_rel,path,_old,new_text)in resolved:
			with path.open('w',encoding=_D,newline='')as handle:handle.write(new_text)
			written.append(path)
	except OSError as exc:
		for path in written:
			for(original,backup)in backups:
				if original==path and backup.exists():shutil.copy2(backup,path);break
		raise PatchApplyError(f"写入工作副本失败，已回滚：{exc}")from exc
	result_hashes={rel:hash_text(new_text)for(rel,_path,_old,new_text)in resolved};application=PatchApplication(application_id=new_id('apply-'),run_id=plan.run_id,patch_id=plan.plan_id,patch_hash=plan.patch_hash,applied_at=datetime.now(timezone.utc).isoformat(timespec=_E),files=[rel for(rel,_path,_old,_new)in resolved],backup_dir=str(backup_dir),result_hashes=result_hashes);logger.info('Patch 已应用：%s，文件 %s',plan.plan_id,application.files);return application