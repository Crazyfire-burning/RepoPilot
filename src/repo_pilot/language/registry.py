'语言注册表。'
from __future__ import annotations
_F='repo_pilot.language.extractors.cpp'
_E='TypeScript'
_D='typescript'
_C='javascript'
_B='python'
_A='repo_pilot.language.extractors.javascript'
from dataclasses import dataclass
from functools import lru_cache
from repo_pilot.language.treesitter_adapter import TreeSitterLanguageAdapter
@dataclass(frozen=True)
class LanguageSpec:language_id:str;display_name:str;extensions:tuple[str,...];grammar:str;extractor_module:str
LANGUAGE_SPECS:tuple[LanguageSpec,...]=(LanguageSpec(_B,'Python',('.py','.pyw'),_B,'repo_pilot.language.extractors.python'),LanguageSpec('java','Java',('.java',),'java','repo_pilot.language.extractors.java'),LanguageSpec(_C,'JavaScript',('.js','.jsx','.mjs','.cjs'),_C,_A),LanguageSpec(_D,_E,('.ts',),_D,_A),LanguageSpec('tsx',_E,('.tsx',),'tsx',_A),LanguageSpec('c','C/C++',('.c',),'c',_F),LanguageSpec('cpp','C/C++',('.cpp','.cc','.cxx','.hpp','.hh','.hxx','.ipp'),'cpp',_F))
SUPPORTED_LANGUAGES:dict[str,LanguageSpec]={spec.language_id:spec for spec in LANGUAGE_SPECS}
EXTENSION_MAP:dict[str,str]={extension:spec.language_id for spec in LANGUAGE_SPECS for extension in spec.extensions}
HEADER_EXTENSIONS={'.h'}
def display_name(language_id:str)->str:
	if language_id=='unknown':return'其他/未知'
	spec=SUPPORTED_LANGUAGES.get(language_id);return spec.display_name if spec else language_id
def is_supported(language_id:str)->bool:return language_id in SUPPORTED_LANGUAGES
@lru_cache(maxsize=16)
def get_adapter(language_id:str)->TreeSitterLanguageAdapter|None:
	spec=SUPPORTED_LANGUAGES.get(language_id)
	if spec is None:return
	return TreeSitterLanguageAdapter(language_id=spec.grammar,display_name=spec.display_name,extensions=set(spec.extensions),extractor_module=spec.extractor_module)
def supported_extensions()->set[str]:return set(EXTENSION_MAP)|HEADER_EXTENSIONS