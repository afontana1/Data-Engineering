from __future__ import annotations

from dataclasses import dataclass

from src.application.ports import OrderRepository, PaymentService
from src.domain.order import Order, OrderItem
from src.domain.pricing import BulkDiscountPolicy


@dataclass(frozen=True)
class CheckoutItem:
    sku: str
    quantity: int
    unit_price_cents: int


class CheckoutService:
    """Application layer around the domain center."""

    def __init__(
        self,
        orders: OrderRepository,
        payments: PaymentService,
        discount_policy: BulkDiscountPolicy,
    ) -> None:
        self.orders = orders
        self.payments = payments
        self.discount_policy = discount_policy

    def checkout(self, customer_id: str, items: list[CheckoutItem]) -> Order:
        order = Order(customer_id=customer_id)
        for item in items:
            order.add_item(
                OrderItem(item.sku, item.quantity, item.unit_price_cents)
            )

        order.apply_discount(self.discount_policy.discount_for(order))
        order.submit()
        self.payments.charge(order.customer_id, order.total_cents)
        self.orders.save(order)
        return order
