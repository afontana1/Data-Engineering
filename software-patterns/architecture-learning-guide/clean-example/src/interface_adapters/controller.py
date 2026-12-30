from __future__ import annotations

from typing import Any

from src.use_cases.boundaries import PlaceOrderInputBoundary, PlaceOrderRequestModel


class PlaceOrderController:
    """Converts transport-shaped data into a use-case request model."""

    def __init__(self, use_case: PlaceOrderInputBoundary) -> None:
        self.use_case = use_case

    def handle(self, raw_request: dict[str, Any]) -> None:
        if not isinstance(raw_request.get('items'), list):
            raise ValueError('items must be a list')
        request_model = PlaceOrderRequestModel(
            customer_id=str(raw_request.get('customer_id', '')),
            items=raw_request['items'],
        )
        self.use_case.execute(request_model)
