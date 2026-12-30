from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.entities.order import Order


@dataclass(frozen=True)
class PlaceOrderRequestModel:
    customer_id: str
    items: list[dict[str, object]]


@dataclass(frozen=True)
class PlaceOrderResponseModel:
    order_id: str
    customer_id: str
    total_cents: int


class PlaceOrderInputBoundary(ABC):
    @abstractmethod
    def execute(self, request: PlaceOrderRequestModel) -> None:
        raise NotImplementedError


class PlaceOrderOutputBoundary(ABC):
    @abstractmethod
    def present(self, response: PlaceOrderResponseModel) -> None:
        raise NotImplementedError


class OrderGateway(ABC):
    @abstractmethod
    def save(self, order: Order) -> None:
        raise NotImplementedError
