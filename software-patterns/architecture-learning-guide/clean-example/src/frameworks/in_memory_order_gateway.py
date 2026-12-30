from __future__ import annotations

from src.entities.order import Order
from src.frameworks.in_memory_database import InMemoryDatabase
from src.interface_adapters.order_mapper import OrderRecordMapper
from src.use_cases.boundaries import OrderGateway


class InMemoryOrderGateway(OrderGateway):
    """Outermost storage implementation of the use-case-owned gateway."""

    def __init__(self, database: InMemoryDatabase) -> None:
        self.database = database

    def save(self, order: Order) -> None:
        self.database.order_rows.append(OrderRecordMapper.to_record(order))
