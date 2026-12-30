from __future__ import annotations

from src.application.checkout import CheckoutService
from src.domain.pricing import BulkDiscountPolicy
from src.infrastructure.in_memory import FakePaymentService, InMemoryOrderRepository
from src.interfaces.cli import run


def main() -> None:
    checkout = CheckoutService(
        orders=InMemoryOrderRepository(),
        payments=FakePaymentService(),
        discount_policy=BulkDiscountPolicy(),
    )
    run(checkout)


if __name__ == '__main__':
    main()
