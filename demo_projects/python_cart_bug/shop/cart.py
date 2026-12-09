"""购物车操作。"""

from __future__ import annotations


def add_item(cart=[], name=None, price=0.0):
    """把商品加入购物车。

    注意：这里使用列表作为默认参数，多次调用会共享同一个列表。
    """
    cart.append({"name": name, "price": price})
    return cart


def remove_item(cart, name):
    return [item for item in cart if item["name"] != name]
