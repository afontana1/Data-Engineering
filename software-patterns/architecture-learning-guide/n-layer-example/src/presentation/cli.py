from __future__ import annotations

from src.application.order_service import OrderService, PlaceOrderRequest


def run(service: OrderService) -> None:
    request = PlaceOrderRequest(
        customer_id='customer-123',
        items=[
            {'sku': 'BOOK-ARCH', 'quantity': 1, 'unit_price_cents': 3200},
            {'sku': 'NOTEBOOK', 'quantity': 2, 'unit_price_cents': 500},
        ],
    )
    order = service.place_order(request)
    print(
        f'Placed order {order.id} for {order.customer_id}: '
        f'${order.total_cents / 100:.2f}'
    )
