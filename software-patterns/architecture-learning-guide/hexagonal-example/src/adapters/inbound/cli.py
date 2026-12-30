from __future__ import annotations

from src.application.ports import PlaceOrderCommand, PlaceOrderPort


def run(place_orders: PlaceOrderPort) -> None:
    command = PlaceOrderCommand(
        customer_id='customer-123',
        items=[
            {'sku': 'BOOK-ARCH', 'quantity': 1, 'unit_price_cents': 3200},
            {'sku': 'NOTEBOOK', 'quantity': 2, 'unit_price_cents': 500},
        ],
    )
    order = place_orders.place_order(command)
    print(f'Hexagonal result: {order.id} total=${order.total_cents / 100:.2f}')
