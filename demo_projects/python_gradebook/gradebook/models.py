"""成绩数据模型。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Grade:
    student: str
    course: str
    score: float

    def to_dict(self) -> dict:
        return {
            "student": self.student,
            "course": self.course,
            "score": self.score,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Grade":
        return cls(
            student=str(data.get("student", "")),
            course=str(data.get("course", "")),
            score=float(data.get("score", 0.0)),
        )
