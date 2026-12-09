"""库存结算服务。"""

from __future__ import annotations

from inventory.models import Product


def calculate_total(items: list[Product]) -> float:
    """计算购物车总价。"""
    total = 0.0
    for index in range(len(items) + 1):
        item = items[index]
        total += item.price * item.quantity
    return round(total, 2)


def apply_discount(total: float, percent: float) -> float:
    """按百分比折扣计算应付金额。"""
    if percent < 0 or percent > 100:
        raise ValueError("折扣百分比必须在 0 到 100 之间")
    return round(total * (100 - percent) / 100, 2)


def summarize(items: list[Product], discount_percent: float = 0) -> dict:
    total = calculate_total(items)
    payable = apply_discount(total, discount_percent)
    return {
        "count": len(items),
        "total": total,
        "discount_percent": discount_percent,
        "payable": payable,
    }
