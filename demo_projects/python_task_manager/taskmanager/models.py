"""任务模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Task:
    task_id: str
    title: str
    done: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def complete(self) -> None:
        self.done = True

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "done": self.done,
            "created_at": self.created_at,
        }
