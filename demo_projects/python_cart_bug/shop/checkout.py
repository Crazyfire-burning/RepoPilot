"""结算逻辑。"""

from __future__ import annotations


def checkout(cart, tax_rate=0.0):
    subtotal = sum(item["price"] for item in cart)
    return round(subtotal * (1 + tax_rate), 2)
