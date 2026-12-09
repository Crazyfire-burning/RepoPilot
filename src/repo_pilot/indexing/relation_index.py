'导入关系索引：依赖、被依赖与未解析依赖。'
from __future__ import annotations
_A='internal'
from collections import defaultdict
from repo_pilot.schemas.project import ImportRecord,RelationRecord
class RelationIndex:
	def __init__(self,imports:list[ImportRecord],relations:list[RelationRecord])->None:self.imports=imports;self.relations=relations
	def imports_of(self,rel_path:str)->list[ImportRecord]:return[record for record in self.imports if record.source_file==rel_path]
	def dependents_of(self,rel_path:str)->list[ImportRecord]:return[record for record in self.imports if record.resolved_path==rel_path]
	def dependencies_of(self,rel_path:str)->list[ImportRecord]:return[record for record in self.imports if record.source_file==rel_path and record.resolved_path]
	def module_usages(self,module:str)->list[ImportRecord]:
		needle=(module or'').strip().lower()
		if not needle:return[]
		return[record for record in self.imports if needle in record.module.lower()]
	def unresolved(self)->list[ImportRecord]:return[record for record in self.imports if record.resolution!=_A]
	def by_module(self)->dict[str,list[ImportRecord]]:
		grouped:dict[str,list[ImportRecord]]=defaultdict(list)
		for record in self.imports:grouped[record.module].append(record)
		return dict(grouped)
	def relation_graph(self)->dict[str,list[str]]:
		graph:dict[str,list[str]]=defaultdict(list)
		for relation in self.relations:
			if relation.to_path:graph[relation.from_path].append(relation.to_path)
		return dict(graph)
	def statistics(self)->dict[str,int]:B='unresolved';A='external';internal=sum(1 for record in self.imports if record.resolution==_A);external=sum(1 for record in self.imports if record.resolution==A);unresolved=sum(1 for record in self.imports if record.resolution==B);return{'total':len(self.imports),_A:internal,A:external,B:unresolved}