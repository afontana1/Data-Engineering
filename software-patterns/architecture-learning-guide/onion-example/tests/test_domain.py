from __future__ import annotations

import unittest

from src.domain.order import Order, OrderItem, OrderStatus
from src.domain.pricing import BulkDiscountPolicy


class DomainTests(unittest.TestCase):
    def test_domain_policy_applies_without_infrastructure(self) -> None:
        order = Order(customer_id='c-1')
        order.add_item(OrderItem('A', 2, 3000))
        order.apply_discount(BulkDiscountPolicy().discount_for(order))
        order.submit()

        self.assertEqual(order.discount_cents, 600)
        self.assertEqual(order.total_cents, 5400)
        self.assertEqual(order.status, OrderStatus.SUBMITTED)


if __name__ == '__main__':
    unittest.main()
