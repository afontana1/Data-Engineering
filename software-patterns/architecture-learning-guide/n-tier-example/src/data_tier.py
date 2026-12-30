from __future__ import annotations

import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


class OrderStore:
    """Persistence owned by the data tier."""

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                'CREATE TABLE IF NOT EXISTS orders ('
                'id TEXT PRIMARY KEY, '
                'customer_id TEXT NOT NULL, '
                'total_cents INTEGER NOT NULL, '
                'payload_json TEXT NOT NULL'
                ')'
            )

    def save(self, order: dict[str, Any]) -> None:
        with self._connect() as connection:
            connection.execute(
                'INSERT INTO orders(id, customer_id, total_cents, payload_json) VALUES (?, ?, ?, ?)',
                (
                    order['id'],
                    order['customer_id'],
                    order['total_cents'],
                    json.dumps(order),
                ),
            )

    def list_all(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                'SELECT payload_json FROM orders ORDER BY rowid'
            ).fetchall()
        return [json.loads(row['payload_json']) for row in rows]


def build_handler(store: OrderStore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, body: Any) -> None:
            encoded = json.dumps(body).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
            if self.path != '/orders':
                self._send_json(404, {'error': 'not found'})
                return
            length = int(self.headers.get('Content-Length', '0'))
            try:
                order = json.loads(self.rfile.read(length))
                store.save(order)
            except (json.JSONDecodeError, KeyError, sqlite3.DatabaseError) as exc:
                self._send_json(400, {'error': str(exc)})
                return
            self._send_json(201, {'stored': True})

        def do_GET(self) -> None:  # noqa: N802
            if self.path != '/orders':
                self._send_json(404, {'error': 'not found'})
                return
            self._send_json(200, {'orders': store.list_all()})

        def log_message(self, format: str, *args: object) -> None:
            return

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--database', required=True)
    args = parser.parse_args()

    server = ThreadingHTTPServer(
        (args.host, args.port),
        build_handler(OrderStore(args.database)),
    )
    server.serve_forever()


if __name__ == '__main__':
    main()
