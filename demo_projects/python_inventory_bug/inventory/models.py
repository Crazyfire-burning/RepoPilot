"""库存领域模型。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Product:
    name: str
    price: float
    quantity: int = 1

    def subtotal(self) -> float:
        return round(self.price * self.quantity, 2)
