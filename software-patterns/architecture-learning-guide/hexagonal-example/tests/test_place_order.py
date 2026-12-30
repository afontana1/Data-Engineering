from __future__ import annotations

import unittest

from src.adapters.outbound.fake_payment import FakePaymentGatewayAdapter
from src.adapters.outbound.in_memory_orders import InMemoryOrderRepositoryAdapter
from src.application.place_order import PlaceOrderService
from src.application.ports import PlaceOrderCommand


class PlaceOrderServiceTests(unittest.TestCase):
    def test_core_uses_outbound_ports(self) -> None:
        orders = InMemoryOrderRepositoryAdapter()
        payments = FakePaymentGatewayAdapter()
        service = PlaceOrderService(orders, payments)

        order = service.place_order(
            PlaceOrderCommand(
                customer_id='c-1',
                items=[{'sku': 'A', 'quantity': 2, 'unit_price_cents': 125}],
            )
        )

        self.assertEqual(orders.orders, [order])
        self.assertEqual(payments.charges, [('c-1', 250)])


if __name__ == '__main__':
    unittest.main()
