from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


def validate_order_request(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        raise ValueError('request body must be a JSON object')
    if not isinstance(payload.get('customer_id'), str) or not payload['customer_id'].strip():
        raise ValueError('customer_id must be a non-empty string')

    items = payload.get('items')
    if not isinstance(items, list) or not items:
        raise ValueError('items must be a non-empty list')

    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f'item {index} must be an object')
        sku = item.get('sku')
        quantity = item.get('quantity')
        unit_price_cents = item.get('unit_price_cents')
        if not isinstance(sku, str) or not sku.strip():
            raise ValueError(f'item {index} has an invalid sku')
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise ValueError(f'item {index} quantity must be a positive integer')
        if not isinstance(unit_price_cents, int) or isinstance(unit_price_cents, bool) or unit_price_cents < 0:
            raise ValueError(f'item {index} unit_price_cents must be a non-negative integer')
        normalized.append(
            {
                'sku': sku.strip(),
                'quantity': quantity,
                'unit_price_cents': unit_price_cents,
            }
        )
    return normalized


def request_json(url: str, method: str, body: Any | None = None) -> Any:
    data = None if body is None else json.dumps(body).encode('utf-8')
    request = Request(url, data=data, method=method)
    request.add_header('Content-Type', 'application/json')
    with urlopen(request, timeout=3) as response:
        return json.loads(response.read())


def build_handler(data_tier_url: str) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, body: Any) -> None:
            encoded = json.dumps(body).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_POST(self) -> None:  # noqa: N802
            if self.path != '/orders':
                self._send_json(404, {'error': 'not found'})
                return
            length = int(self.headers.get('Content-Length', '0'))
            try:
                payload = json.loads(self.rfile.read(length))
                items = validate_order_request(payload)
                order = {
                    'id': str(uuid4()),
                    'customer_id': payload['customer_id'].strip(),
                    'items': items,
                    'total_cents': sum(
                        item['quantity'] * item['unit_price_cents'] for item in items
                    ),
                    'status': 'placed',
                }
                request_json(f'{data_tier_url}/orders', 'POST', order)
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json(400, {'error': str(exc)})
                return
            except (HTTPError, URLError, TimeoutError) as exc:
                self._send_json(502, {'error': f'data tier unavailable: {exc}'})
                return
            self._send_json(201, order)

        def do_GET(self) -> None:  # noqa: N802
            if self.path != '/orders':
                self._send_json(404, {'error': 'not found'})
                return
            try:
                body = request_json(f'{data_tier_url}/orders', 'GET')
            except (HTTPError, URLError, TimeoutError) as exc:
                self._send_json(502, {'error': f'data tier unavailable: {exc}'})
                return
            self._send_json(200, body)

        def log_message(self, format: str, *args: object) -> None:
            return

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--data-tier-url', required=True)
    args = parser.parse_args()

    server = ThreadingHTTPServer(
        (args.host, args.port),
        build_handler(args.data_tier_url.rstrip('/')),
    )
    server.serve_forever()


if __name__ == '__main__':
    main()
