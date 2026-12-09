"""库存管理演示包。"""

from inventory.models import Product
from inventory.service import apply_discount, calculate_total, summarize

__all__ = ["Product", "apply_discount", "calculate_total", "summarize"]
