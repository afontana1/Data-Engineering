from __future__ import annotations

from src.domain.order import Order


class BulkDiscountPolicy:
    """A domain policy: orders at or above $50 receive a 10% discount."""

    threshold_cents = 5000
    percentage = 10

    def discount_for(self, order: Order) -> int:
        if order.subtotal_cents < self.threshold_cents:
            return 0
        return order.subtotal_cents * self.percentage // 100
