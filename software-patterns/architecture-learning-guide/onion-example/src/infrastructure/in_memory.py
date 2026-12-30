from __future__ import annotations

from src.application.ports import OrderRepository, PaymentService
from src.domain.order import Order


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self.orders: list[Order] = []

    def save(self, order: Order) -> None:
        self.orders.append(order)


class FakePaymentService(PaymentService):
    def __init__(self) -> None:
        self.charges: list[tuple[str, int]] = []

    def charge(self, customer_id: str, amount_cents: int) -> str:
        self.charges.append((customer_id, amount_cents))
        return f'charge-{len(self.charges)}'
