from __future__ import annotations

from typing import Any

from src.entities.order import Order


class OrderRecordMapper:
    """Translates an inner entity into an outer storage-shaped record."""

    @staticmethod
    def to_record(order: Order) -> dict[str, Any]:
        return {
            'id': order.id,
            'customer_id': order.customer_id,
            'total_cents': order.total_cents,
            'item_count': len(order.items),
        }
