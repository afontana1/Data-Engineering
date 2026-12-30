from __future__ import annotations

from src.application.checkout import CheckoutItem, CheckoutService


def run(checkout: CheckoutService) -> None:
    order = checkout.checkout(
        customer_id='customer-123',
        items=[
            CheckoutItem('BOOK-ARCH', 2, 3200),
            CheckoutItem('NOTEBOOK', 2, 500),
        ],
    )
    print(
        f'Onion result: subtotal=${order.subtotal_cents / 100:.2f}, '
        f'discount=${order.discount_cents / 100:.2f}, '
        f'total=${order.total_cents / 100:.2f}'
    )
