from __future__ import annotations

from src.frameworks.cli import run
from src.frameworks.in_memory_database import InMemoryDatabase
from src.interface_adapters.controller import PlaceOrderController
from src.frameworks.in_memory_order_gateway import InMemoryOrderGateway
from src.interface_adapters.presenter import PlaceOrderPresenter
from src.use_cases.place_order import PlaceOrderInteractor


def main() -> None:
    database = InMemoryDatabase()
    gateway = InMemoryOrderGateway(database)
    presenter = PlaceOrderPresenter()
    use_case = PlaceOrderInteractor(gateway, presenter)
    controller = PlaceOrderController(use_case)
    run(controller, presenter)


if __name__ == '__main__':
    main()
