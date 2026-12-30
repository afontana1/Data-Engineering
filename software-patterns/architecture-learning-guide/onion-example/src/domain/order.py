from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4


class OrderStatus(str, Enum):
    DRAFT = 'draft'
    SUBMITTED = 'submitted'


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


@dataclass
class Order:
    customer_id: str
    id: str = field(default_factory=lambda: str(uuid4()))
    items: list[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT
    discount_cents: int = 0

    def add_item(self, item: OrderItem) -> None:
        if self.status is not OrderStatus.DRAFT:
            raise ValueError('submitted orders cannot be changed')
        self.items.append(item)

    @property
    def subtotal_cents(self) -> int:
        return sum(item.subtotal_cents for item in self.items)

    @property
    def total_cents(self) -> int:
        return max(0, self.subtotal_cents - self.discount_cents)

    def apply_discount(self, discount_cents: int) -> None:
        if discount_cents < 0 or discount_cents > self.subtotal_cents:
            raise ValueError('invalid discount')
        self.discount_cents = discount_cents

    def submit(self) -> None:
        if not self.customer_id.strip():
            raise ValueError('customer_id is required')
        if not self.items:
            raise ValueError('an order needs at least one item')
        self.status = OrderStatus.SUBMITTED
