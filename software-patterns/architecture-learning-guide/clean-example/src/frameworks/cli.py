from __future__ import annotations

from src.interface_adapters.controller import PlaceOrderController
from src.interface_adapters.presenter import PlaceOrderPresenter


def run(controller: PlaceOrderController, presenter: PlaceOrderPresenter) -> None:
    raw_request = {
        'customer_id': 'customer-123',
        'items': [
            {'sku': 'BOOK-ARCH', 'quantity': 1, 'unit_price_cents': 3200},
            {'sku': 'NOTEBOOK', 'quantity': 2, 'unit_price_cents': 500},
        ],
    }
    controller.handle(raw_request)
    print(f'Clean Architecture view model: {presenter.view_model}')
