from __future__ import annotations

from typing import Any


class InMemoryDatabase:
    """An outermost storage detail with no business behavior."""

    def __init__(self) -> None:
        self.order_rows: list[dict[str, Any]] = []
