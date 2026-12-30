from __future__ import annotations

from src.application.order_service import OrderService
from src.data_access.order_repository import InMemoryOrderRepository
from src.presentation.cli import run


def main() -> None:
    repository = InMemoryOrderRepository()
    service = OrderService(repository)
    run(service)


if __name__ == '__main__':
    main()
