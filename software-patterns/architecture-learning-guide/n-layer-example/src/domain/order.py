from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4


@dataclass(frozen=True)
class OrderItem:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise ValueError('sku is required')
        if self.quantity <= 0:
            raise ValueError('quantity must be positive')
        if self.unit_price_cents < 0:
            raise ValueError('unit price cannot be negative')

    @property
    def subtotal_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass(frozen=True)
class Order:
    id: str
    customer_id: str
    items: tuple[OrderItem, ...]

    @classmethod
    def create(cls, customer_id: str, items: list[OrderItem]) -> 'Order':
        if not customer_id.strip():
            raise ValueError('customer_id is required')
        if not items:
            raise ValueError('an order needs at least one item')
        return cls(str(uuid4()), customer_id.strip(), tuple(items))

    @property
    def total_cents(self) -> int:
        return sum(item.subtotal_cents for item in self.items)
