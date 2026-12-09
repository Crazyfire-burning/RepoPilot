"""任务服务。"""

from __future__ import annotations

from uuid import uuid4

from taskmanager.models import Task
from taskmanager.storage import TaskStorage


class TaskService:
    def __init__(self, storage: TaskStorage) -> None:
        self.storage = storage

    def list_tasks(self) -> list[Task]:
        return [Task(**item) for item in self.storage.load()]

    def add(self, title: str) -> Task:
        task = Task(task_id=uuid4().hex[:8], title=title)
        tasks = self.list_tasks()
        tasks.append(task)
        self._persist(tasks)
        return task

    def complete(self, task_id: str) -> Task | None:
        tasks = self.list_tasks()
        found = None
        for task in tasks:
            if task.task_id == task_id:
                task.complete()
                found = task
                break
        if found:
            self._persist(tasks)
        return found

    def pending(self) -> list[Task]:
        return [task for task in self.list_tasks() if not task.done]

    def _persist(self, tasks: list[Task]) -> None:
        self.storage.save([task.to_dict() for task in tasks])
