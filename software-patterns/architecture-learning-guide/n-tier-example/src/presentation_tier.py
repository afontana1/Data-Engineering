from __future__ import annotations

import json
from typing import Any
from urllib.request import Request, urlopen


def call_json(url: str, method: str, body: Any | None = None) -> Any:
    data = None if body is None else json.dumps(body).encode('utf-8')
    request = Request(url, data=data, method=method)
    request.add_header('Content-Type', 'application/json')
    with urlopen(request, timeout=3) as response:
        return json.loads(response.read())


def place_example_order(application_url: str) -> dict[str, Any]:
    payload = {
        'customer_id': 'customer-123',
        'items': [
            {'sku': 'BOOK-ARCH', 'quantity': 1, 'unit_price_cents': 3200},
            {'sku': 'NOTEBOOK', 'quantity': 2, 'unit_price_cents': 500},
        ],
    }
    return call_json(f'{application_url}/orders', 'POST', payload)


def list_orders(application_url: str) -> list[dict[str, Any]]:
    return call_json(f'{application_url}/orders', 'GET')['orders']
