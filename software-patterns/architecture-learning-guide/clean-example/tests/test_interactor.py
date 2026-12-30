from __future__ import annotations

import unittest

from src.entities.order import Order
from src.use_cases.boundaries import (
    OrderGateway,
    PlaceOrderOutputBoundary,
    PlaceOrderRequestModel,
    PlaceOrderResponseModel,
)
from src.use_cases.place_order import PlaceOrderInteractor


class SpyGateway(OrderGateway):
    def __init__(self) -> None:
        self.saved: list[Order] = []

    def save(self, order: Order) -> None:
        self.saved.append(order)


class SpyPresenter(PlaceOrderOutputBoundary):
    def __init__(self) -> None:
        self.response: PlaceOrderResponseModel | None = None

    def present(self, response: PlaceOrderResponseModel) -> None:
        self.response = response


class PlaceOrderInteractorTests(unittest.TestCase):
    def test_use_case_has_no_framework_dependency(self) -> None:
        gateway = SpyGateway()
        presenter = SpyPresenter()
        interactor = PlaceOrderInteractor(gateway, presenter)

        interactor.execute(
            PlaceOrderRequestModel(
                customer_id='c-1',
                items=[{'sku': 'A', 'quantity': 2, 'unit_price_cents': 125}],
            )
        )

        self.assertEqual(len(gateway.saved), 1)
        self.assertIsNotNone(presenter.response)
        assert presenter.response is not None
        self.assertEqual(presenter.response.total_cents, 250)


if __name__ == '__main__':
    unittest.main()
