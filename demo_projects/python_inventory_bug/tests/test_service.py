"""库存结算测试。"""

from __future__ import annotations

import pytest

from inventory.models import Product
from inventory.service import apply_discount, calculate_total, summarize


def test_total_single_item() -> None:
    assert calculate_total([Product("苹果", 10.0, 2)]) == 20.0


def test_total_multiple_items() -> None:
    items = [Product("键盘", 299.0, 1), Product("鼠标", 99.0, 2)]
    assert calculate_total(items) == 497.0


def test_summary_with_discount() -> None:
    items = [Product("显示器", 1000.0, 1), Product("线材", 50.0, 2)]
    result = summarize(items, discount_percent=10)
    assert result["total"] == 1100.0
    assert result["payable"] == 990.0


def test_discount_range() -> None:
    with pytest.raises(ValueError):
        apply_discount(100.0, 120)
