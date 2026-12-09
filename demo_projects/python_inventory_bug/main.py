"""命令行入口。"""

from __future__ import annotations

from inventory.models import Product
from inventory.report import format_receipt


def main() -> None:
    items = [
        Product("键盘", 299.0, 1),
        Product("鼠标", 99.0, 2),
    ]
    print(format_receipt(items, discount_percent=10))


if __name__ == "__main__":
    main()
