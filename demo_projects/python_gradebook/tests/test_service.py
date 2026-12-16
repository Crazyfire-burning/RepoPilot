"""成绩服务测试。"""

from __future__ import annotations

from gradebook.service import GradeService
from gradebook.storage import JsonStorage


def test_add_and_summary(tmp_path) -> None:
    service = GradeService(JsonStorage(tmp_path / "grades.json"))
    service.add_grade("张三", "数学", 92)
    service.add_grade("张三", "英语", 84)
    summary = service.summary("张三")
    assert summary["average"] == 88.0
    assert summary["grade"] == "B"


def test_course_ranking(tmp_path) -> None:
    service = GradeService(JsonStorage(tmp_path / "grades.json"))
    service.add_grade("张三", "数学", 92)
    service.add_grade("李四", "数学", 78)
    service.add_grade("王五", "数学", 88)
    service.add_grade("张三", "英语", 60)
    assert service.course_ranking("数学") == [("张三", 92.0), ("王五", 88.0), ("李四", 78.0)]
