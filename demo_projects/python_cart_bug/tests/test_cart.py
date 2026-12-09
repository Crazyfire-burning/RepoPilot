"""购物车测试。"""

from __future__ import annotations

from shop.cart import add_item, remove_item
from shop.checkout import checkout


def test_add_item_returns_one_item() -> None:
    cart = add_item(name="苹果", price=3.0)
    assert len(cart) == 1


def test_default_cart_is_not_shared() -> None:
    first = add_item(name="苹果", price=3.0)
    second = add_item(name="面包", price=5.0)
    assert len(first) == 1
    assert len(second) == 1


def test_checkout() -> None:
    cart = [{"name": "苹果", "price": 3.0}, {"name": "面包", "price": 5.0}]
    assert checkout(cart, tax_rate=0.1) == 8.8


def test_remove_item() -> None:
    cart = [{"name": "苹果", "price": 3.0}]
    assert remove_item(cart, "苹果") == []
