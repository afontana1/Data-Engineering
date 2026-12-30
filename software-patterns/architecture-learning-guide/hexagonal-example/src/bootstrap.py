from __future__ import annotations

from src.adapters.inbound.cli import run
from src.adapters.outbound.fake_payment import FakePaymentGatewayAdapter
from src.adapters.outbound.in_memory_orders import InMemoryOrderRepositoryAdapter
from src.application.place_order import PlaceOrderService


def main() -> None:
    orders = InMemoryOrderRepositoryAdapter()
    payments = FakePaymentGatewayAdapter()
    use_case = PlaceOrderService(orders, payments)
    run(use_case)


if __name__ == '__main__':
    main()
