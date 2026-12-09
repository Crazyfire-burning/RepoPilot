"""收据格式化。"""

from __future__ import annotations

from inventory.models import Product
from inventory.service import summarize


def format_receipt(items: list[Product], discount_percent: float = 0) -> str:
    summary = summarize(items, discount_percent)
    lines = ["=== 库存结算收据 ==="]
    for item in items:
        lines.append(f"{item.name} x{item.quantity}  {item.subtotal():.2f}")
    lines.append(f"合计：{summary['total']:.2f}")
    if discount_percent:
        lines.append(f"折扣：{discount_percent}%")
        lines.append(f"应付：{summary['payable']:.2f}")
    return "\n".join(lines)
