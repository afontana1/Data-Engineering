from __future__ import annotations

from dataclasses import dataclass

from src.data_access.order_repository import OrderRepository
from src.domain.order import Order, OrderItem


@dataclass(frozen=True)
class PlaceOrderRequest:
    customer_id: str
    items: list[dict[str, object]]


class OrderService:
    """Application-layer coordinator."""

    def __init__(self, repository: OrderRepository) -> None:
        self.repository = repository

    def place_order(self, request: PlaceOrderRequest) -> Order:
        items = [
            OrderItem(
                sku=str(item['sku']),
                quantity=int(item['quantity']),
                unit_price_cents=int(item['unit_price_cents']),
            )
            for item in request.items
        ]
        order = Order.create(request.customer_id, items)
        self.repository.save(order)
        return order

    def list_orders(self) -> list[Order]:
        return self.repository.list_all()
