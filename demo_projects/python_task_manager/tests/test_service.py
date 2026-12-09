"""任务服务测试。"""

from __future__ import annotations

from taskmanager.service import TaskService
from taskmanager.storage import TaskStorage


def test_add_and_list(tmp_path) -> None:
    service = TaskService(TaskStorage(tmp_path / "tasks.json"))
    task = service.add("写作业")
    assert service.list_tasks()[0].title == "写作业"
    assert task.done is False


def test_complete(tmp_path) -> None:
    service = TaskService(TaskStorage(tmp_path / "tasks.json"))
    task = service.add("复习")
    completed = service.complete(task.task_id)
    assert completed is not None and completed.done is True
    assert service.pending() == []
