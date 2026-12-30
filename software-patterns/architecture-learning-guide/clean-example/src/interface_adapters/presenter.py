from __future__ import annotations

from typing import Any

from src.use_cases.boundaries import PlaceOrderOutputBoundary, PlaceOrderResponseModel


class PlaceOrderPresenter(PlaceOrderOutputBoundary):
    """Converts use-case output into a delivery-friendly view model."""

    def __init__(self) -> None:
        self.view_model: dict[str, Any] | None = None

    def present(self, response: PlaceOrderResponseModel) -> None:
        self.view_model = {
            'order_id': response.order_id,
            'customer_id': response.customer_id,
            'total': f'${response.total_cents / 100:.2f}',
            'message': 'Order placed successfully',
        }
