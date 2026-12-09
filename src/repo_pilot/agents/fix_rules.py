'确定性修复规则库（离线模式）。\n\n用于在没有 LLM 时仍能完成「定位 → 方案 → Patch」闭环。规则只覆盖\n可安全静态识别的常见错误；每条规则都记录 rule_id，最终报告会说明\n使用了哪条规则，避免把启发式结果伪装成确定事实。\n'
from __future__ import annotations
_H='js-strict-equality'
_G='py-bare-except'
_F='py-none-comparison'
_E='py-mutable-default'
_D='py-off-by-one-range'
_C='python'
_B='\n'
_A=None
import re
from dataclasses import dataclass
@dataclass
class RuleMatch:rule_id:str;description:str;new_content:str;line:int;risk:str;evidence:str
def _line_of(text:str,offset:int)->int:return text[:offset].count(_B)+1
def _rule_off_by_one(text:str)->RuleMatch|_A:
	pattern=re.compile('range\\(\\s*len\\(\\s*([A-Za-z_][\\w\\.]*)\\s*\\)\\s*\\+\\s*1\\s*\\)');match=pattern.search(text)
	if not match:return
	new_text=text[:match.start()]+f"range(len({match.group(1)}))"+text[match.end():];return RuleMatch(rule_id=_D,description='遍历 range(len(x) + 1) 会越界访问最后一个元素之后的位置',new_content=new_text,line=_line_of(text,match.start()),risk='若原本有意遍历到哨兵位置，需要人工确认；当前按标准 0..n-1 修正。',evidence=match.group(0))
_MUTABLE_DEFAULT=re.compile('^(?P<indent>[ \\t]*)(?P<async>async\\s+)?def\\s+(?P<name>\\w+)\\s*\\((?P<params>[^)]*)\\)\\s*:',re.MULTILINE)
def _rule_mutable_default(text:str)->RuleMatch|_A:
	for match in _MUTABLE_DEFAULT.finditer(text):
		params=match.group('params');replacements:list[tuple[str,str]]=[];new_params=params
		for param in re.split(',\\s*(?=[A-Za-z_*])',params):
			default_match=re.match('^\\s*([A-Za-z_]\\w*)\\s*=\\s*(\\[\\]|\\{\\})\\s*$',param)
			if default_match:name=default_match.group(1);literal=default_match.group(2);new_params=re.sub(rf"\b{re.escape(name)}\s*=\s*{re.escape(literal)}",f"{name}=None",new_params);replacements.append((name,literal))
		if not replacements:continue
		line_start=text.rfind(_B,0,match.start())+1;line_end=text.find(_B,match.end())
		if line_end==-1:line_end=len(text)
		header=text[line_start:match.end()];new_header=header.replace(params,new_params,1);rest=text[line_end:];body_indent=match.group('indent')+'    '
		for line in rest.splitlines(keepends=True):
			if not line.strip():continue
			body_indent=' '*(len(line)-len(line.lstrip()));break
		guards=[f"if {name} is None:\n{body_indent}    {name} = {literal}"for(name,literal)in replacements];guard_block=''.join(f"{body_indent}{guard}\n"for guard in guards);rest_body=rest.lstrip(_B);body_lines=rest_body.splitlines(keepends=True);insert_at=0;first_index=next((i for(i,line)in enumerate(body_lines)if line.strip()),_A)
		if first_index is not _A:
			first_line=body_lines[first_index].strip();quote_match=re.match('^[rRuUbBfF]{0,2}(\\"\\"\\"|\'\'\')',first_line)
			if quote_match:
				quote=quote_match.group(1);block=''.join(body_lines[first_index:]);first_open=block.find(quote);close=block.find(quote,first_open+3)if first_open!=-1 else-1
				if close!=-1:
					end_offset=close+3;consumed=0
					for index in range(first_index,len(body_lines)):
						consumed+=len(body_lines[index])
						if consumed>=end_offset:insert_at=index+1;break
		new_body=''.join(body_lines[:insert_at])+guard_block+''.join(body_lines[insert_at:]);new_text=text[:line_start]+new_header+_B+new_body
		if not text.endswith(_B)and new_text.endswith(_B):new_text=new_text.rstrip(_B)
		return RuleMatch(rule_id=_E,description='可变对象作为默认参数会在多次调用之间共享，导致状态污染',new_content=new_text,line=_line_of(text,match.start()),risk='函数行为从共享默认值变为每次新建；若调用方依赖共享状态需人工确认。',evidence=f"{match.group("name")}({params})")
def _rule_none_comparison(text:str)->RuleMatch|_A:
	for(pattern,replacement,description)in((re.compile('([A-Za-z_][\\w\\.]*)\\s*==\\s*None'),'\\1 is None','与 None 比较应使用 is'),(re.compile('([A-Za-z_][\\w\\.]*)\\s*!=\\s*None'),'\\1 is not None','与 None 比较应使用 is not')):
		match=pattern.search(text)
		if not match:continue
		new_text=text[:match.start()]+pattern.sub(replacement,match.group(0),count=1)+text[match.end():];return RuleMatch(rule_id=_F,description=description,new_content=new_text,line=_line_of(text,match.start()),risk='对重载了 __eq__ 的对象，语义可能不同；当前对象为 None 字面量比较，风险低。',evidence=match.group(0))
def _rule_bare_except(text:str)->RuleMatch|_A:
	pattern=re.compile('^([ \\t]*)except\\s*:',re.MULTILINE);match=pattern.search(text)
	if not match:return
	new_text=text[:match.start()]+f"{match.group(1)}except Exception:"+text[match.end():];return RuleMatch(rule_id=_G,description='裸 except 会吞掉 KeyboardInterrupt/SystemExit 等异常',new_content=new_text,line=_line_of(text,match.start()),risk='捕获范围收窄后，原本被静默吞掉的异常可能显式暴露。',evidence=match.group(0).strip())
def _rule_js_loose_equality(text:str)->RuleMatch|_A:
	pattern=re.compile('(?<![=!<>])(==|!=)(?!=)\\s*([\'\\"][^\'\\"]*[\'\\"]|-?\\d+(?:\\.\\d+)?)');match=pattern.search(text)
	if not match:return
	operator='==='if match.group(1)=='=='else'!==';new_text=text[:match.start()]+f"{operator} {match.group(2)}"+text[match.end():];return RuleMatch(rule_id=_H,description='与字面量比较时使用宽松相等会触发隐式类型转换',new_content=new_text,line=_line_of(text,match.start()),risk='严格相等会改变 null/undefined 或数字字符串的旧行为。',evidence=match.group(0))
RULES:list[tuple[str,set[str],callable]]=[(_D,{_C},_rule_off_by_one),(_E,{_C},_rule_mutable_default),(_F,{_C},_rule_none_comparison),(_G,{_C},_rule_bare_except),(_H,{'javascript','typescript','tsx'},_rule_js_loose_equality)]
def apply_rules(text:str,language:str,*,excluded_rules:set[str]|_A=_A)->RuleMatch|_A:
	excluded=excluded_rules or set()
	for(rule_id,languages,function)in RULES:
		if rule_id in excluded or language not in languages:continue
		match=function(text)
		if match is not _A:return match