"""PythonCallAnalyzer 的方法解析和嵌套作用域回归。"""

from __future__ import annotations

from repo_pilot.indexing.python_call_analyzer import PythonCallAnalyzer


def test_self_method_selection_does_not_pick_other_methods():
    source = """
class A:
    def save(self):
        return 1
    def load(self):
        return 2
    def run(self):
        self.save()
        self.not_exists()
"""
    analysis = PythonCallAnalyzer().analyze({"a.py": source}, [], [])
    calls = [call for call in analysis.calls if call.callee_name in {"save", "not_exists"}]
    save = next(call for call in calls if call.callee_name == "save")
    missing = next(call for call in calls if call.callee_name == "not_exists")
    assert save.resolution == "resolved"
    assert missing.resolution == "unresolved"
    assert missing.callee_id is None


def test_nested_functions_keep_full_scope_and_self_type_hint():
    source = """
class Product:
    def save(self):
        return self
    def run(self):
        def inner():
            def deep():
                item = Product()
                item.save()
            deep()
        inner()
"""
    analysis = PythonCallAnalyzer().analyze({"a.py": source}, [], [])
    names = {item.qualified_name for item in analysis.functions}
    assert "Product.run.inner.deep" in names
    save_calls = [call for call in analysis.calls if call.callee_name == "save"]
    assert save_calls and save_calls[0].resolution == "resolved"
