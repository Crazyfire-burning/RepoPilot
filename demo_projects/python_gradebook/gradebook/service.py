"""成绩业务编排。"""

from __future__ import annotations

from gradebook.analytics import average, letter_grade
from gradebook.models import Grade
from gradebook.storage import JsonStorage


class GradeService:
    def __init__(self, storage: JsonStorage) -> None:
        self.storage = storage

    def list_grades(self) -> list[Grade]:
        return [Grade.from_dict(item) for item in self.storage.load()]

    def add_grade(self, student: str, course: str, score: float) -> Grade:
        grade = Grade(student=student, course=course, score=score)
        grades = self.list_grades()
        grades.append(grade)
        self._persist(grades)
        return grade

    def student_average(self, student: str) -> float:
        scores = [grade.score for grade in self.list_grades() if grade.student == student]
        return average(scores)

    def summary(self, student: str) -> dict:
        average_score = self.student_average(student)
        return {
            "student": student,
            "average": average_score,
            "grade": letter_grade(average_score),
        }

    def course_ranking(self, course: str) -> list[tuple[str, float]]:
        scores_by_student: dict[str, list[float]] = {}
        for grade in self.list_grades():
            if grade.course != course:
                continue
            scores_by_student.setdefault(grade.student, []).append(grade.score)
        rows = [(student, average(scores)) for student, scores in scores_by_student.items()]
        rows.sort(key=lambda item: item[1], reverse=True)
        return rows

    def _persist(self, grades: list[Grade]) -> None:
        self.storage.save([grade.to_dict() for grade in grades])
