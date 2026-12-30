from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.order import Order


class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order) -> None:
        raise NotImplementedError


class PaymentService(ABC):
    @abstractmethod
    def charge(self, customer_id: str, amount_cents: int) -> str:
        raise NotImplementedError
