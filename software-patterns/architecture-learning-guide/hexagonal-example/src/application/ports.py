from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.domain.order import Order


@dataclass(frozen=True)
class PlaceOrderCommand:
    customer_id: str
    items: list[dict[str, object]]


class PlaceOrderPort(ABC):
    """Inbound port: a capability offered by the application."""

    @abstractmethod
    def place_order(self, command: PlaceOrderCommand) -> Order:
        raise NotImplementedError


class OrderRepositoryPort(ABC):
    """Outbound port: persistence capability required by the application."""

    @abstractmethod
    def save(self, order: Order) -> None:
        raise NotImplementedError


class PaymentGatewayPort(ABC):
    """Outbound port: payment capability required by the application."""

    @abstractmethod
    def charge(self, customer_id: str, amount_cents: int) -> str:
        raise NotImplementedError
