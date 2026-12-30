from __future__ import annotations

from src.entities.order import Order, OrderItem
from src.use_cases.boundaries import (
    OrderGateway,
    PlaceOrderInputBoundary,
    PlaceOrderOutputBoundary,
    PlaceOrderRequestModel,
    PlaceOrderResponseModel,
)


class PlaceOrderInteractor(PlaceOrderInputBoundary):
    """Application-specific policy, independent of delivery and storage."""

    def __init__(self, orders: OrderGateway, output: PlaceOrderOutputBoundary) -> None:
        self.orders = orders
        self.output = output

    def execute(self, request: PlaceOrderRequestModel) -> None:
        items = [
            OrderItem(
                sku=str(item['sku']),
                quantity=int(item['quantity']),
                unit_price_cents=int(item['unit_price_cents']),
            )
            for item in request.items
        ]
        order = Order.create(request.customer_id, items)
        self.orders.save(order)
        self.output.present(
            PlaceOrderResponseModel(
                order_id=order.id,
                customer_id=order.customer_id,
                total_cents=order.total_cents,
            )
        )
