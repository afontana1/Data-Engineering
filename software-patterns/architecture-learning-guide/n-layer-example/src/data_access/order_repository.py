from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.order import Order


class OrderRepository(ABC):
    """A data-access-layer abstraction used by the application layer."""

    @abstractmethod
    def save(self, order: Order) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> list[Order]:
        raise NotImplementedError


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._orders: list[Order] = []

    def save(self, order: Order) -> None:
        self._orders.append(order)

    def list_all(self) -> list[Order]:
        return list(self._orders)
