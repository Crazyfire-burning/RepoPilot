"""成绩计算测试。"""

from __future__ import annotations

from gradebook.analytics import average, letter_grade, weighted_average


def test_average() -> None:
    assert average([80, 90, 100]) == 90.0
    assert average([]) == 0.0


def test_weighted_average() -> None:
    assert weighted_average([80, 100], [1, 3]) == 95.0
    assert weighted_average([80], [1, 2]) == 0.0
    assert weighted_average([80, 90], [0, 0]) == 0.0


def test_letter_grade() -> None:
    assert letter_grade(95) == "A"
    assert letter_grade(82) == "B"
    assert letter_grade(60) == "C"
    assert letter_grade(59) == "D"
