from __future__ import annotations

import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .presentation_tier import list_orders, place_example_order


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def wait_for_port(port: int, timeout_seconds: float = 5.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.1):
                return
        except OSError:
            time.sleep(0.05)
    raise TimeoutError(f'port {port} did not become ready')


def main() -> None:
    data_port = free_port()
    app_port = free_port()

    with tempfile.TemporaryDirectory() as temporary_directory:
        database = str(Path(temporary_directory) / 'orders.sqlite3')
        data_process = subprocess.Popen(
            [
                sys.executable,
                '-m',
                'src.data_tier',
                '--port',
                str(data_port),
                '--database',
                database,
            ]
        )
        app_process: subprocess.Popen[bytes] | None = None
        try:
            wait_for_port(data_port)
            app_process = subprocess.Popen(
                [
                    sys.executable,
                    '-m',
                    'src.application_tier',
                    '--port',
                    str(app_port),
                    '--data-tier-url',
                    f'http://127.0.0.1:{data_port}',
                ]
            )
            wait_for_port(app_port)

            application_url = f'http://127.0.0.1:{app_port}'
            created = place_example_order(application_url)
            stored = list_orders(application_url)

            print('Created through the presentation tier:')
            print(json.dumps(created, indent=2))
            print('\nRead back through both network boundaries:')
            print(json.dumps(stored, indent=2))
        finally:
            if app_process is not None:
                app_process.terminate()
                app_process.wait(timeout=3)
            data_process.terminate()
            data_process.wait(timeout=3)


if __name__ == '__main__':
    main()
