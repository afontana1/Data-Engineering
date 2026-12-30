from __future__ import annotations

from src.application.ports import OrderRepositoryPort
from src.domain.order import Order


class InMemoryOrderRepositoryAdapter(OrderRepositoryPort):
    def __init__(self) -> None:
        self.orders: list[Order] = []

    def save(self, order: Order) -> None:
        self.orders.append(order)
