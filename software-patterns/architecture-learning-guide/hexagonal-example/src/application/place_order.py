from __future__ import annotations

from src.application.ports import (
    OrderRepositoryPort,
    PaymentGatewayPort,
    PlaceOrderCommand,
    PlaceOrderPort,
)
from src.domain.order import Order, OrderItem


class PlaceOrderService(PlaceOrderPort):
    def __init__(
        self,
        orders: OrderRepositoryPort,
        payments: PaymentGatewayPort,
    ) -> None:
        self.orders = orders
        self.payments = payments

    def place_order(self, command: PlaceOrderCommand) -> Order:
        items = [
            OrderItem(
                sku=str(item['sku']),
                quantity=int(item['quantity']),
                unit_price_cents=int(item['unit_price_cents']),
            )
            for item in command.items
        ]
        order = Order.create(command.customer_id, items)
        self.payments.charge(order.customer_id, order.total_cents)
        self.orders.save(order)
        return order
