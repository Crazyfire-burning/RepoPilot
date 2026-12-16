"""纯计算逻辑：平均值、加权平均值与等级。"""

from __future__ import annotations


def average(scores: list[float]) -> float:
    if not scores:
        return 0.0
    total = sum(scores)
    count = len(scores)
    result = total / count
    return result


def weighted_average(scores: list[float], weights: list[float]) -> float:
    if not scores or len(scores) != len(weights):
        return 0.0
    total = 0.0
    weight_sum = 0.0
    for score, weight in zip(scores, weights):
        total = total + score * weight
        weight_sum = weight_sum + weight
    if weight_sum == 0:
        return 0.0
    return total / weight_sum


def letter_grade(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 60:
        return "C"
    return "D"
