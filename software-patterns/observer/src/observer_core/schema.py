"""Event schema validation utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable

try:  # pragma: no cover - import style depends on execution context
    from .events import TopicEvent
except ImportError:  # pragma: no cover
    from events import TopicEvent


class EventSchema(ABC):
    """Validation contract for topic events."""

    @abstractmethod
    def validate(self, event: TopicEvent) -> None:
        """Raise ValueError when event is invalid."""


class CallableSchema(EventSchema):
    """Wrap a callable validator into an EventSchema object."""

    def __init__(self, validator: Callable[[TopicEvent], bool | None]):
        self._validator = validator

    def validate(self, event: TopicEvent) -> None:
        result = self._validator(event)
        if result is False:
            raise ValueError("event failed schema validation")


class TuplePayloadSchema(EventSchema):
    """Simple payload tuple schema using type checks by position."""

    def __init__(self, *types: type[Any]):
        self._types = types

    def validate(self, event: TopicEvent) -> None:
        if len(event.payload) != len(self._types):
            raise ValueError(
                f"expected payload length {len(self._types)}, got {len(event.payload)}"
            )
        for index, (value, expected) in enumerate(zip(event.payload, self._types)):
            if not isinstance(value, expected):
                raise ValueError(
                    f"payload[{index}] expected {expected.__name__}, got {type(value).__name__}"
                )
