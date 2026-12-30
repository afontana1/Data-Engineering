from __future__ import annotations

import unittest

from src.application.order_service import OrderService, PlaceOrderRequest
from src.data_access.order_repository import InMemoryOrderRepository


class OrderServiceTests(unittest.TestCase):
    def test_places_and_saves_an_order(self) -> None:
        repository = InMemoryOrderRepository()
        service = OrderService(repository)

        order = service.place_order(
            PlaceOrderRequest(
                customer_id='c-1',
                items=[{'sku': 'A', 'quantity': 2, 'unit_price_cents': 125}],
            )
        )

        self.assertEqual(order.total_cents, 250)
        self.assertEqual(repository.list_all(), [order])


if __name__ == '__main__':
    unittest.main()
