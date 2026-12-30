"""Typed event models for common observer flows."""

from __future__ import annotations

from dataclasses import dataclass, field
from time import time
from typing import Any
from uuid import uuid4


@dataclass(frozen=True)
class ValueChanged:
    """Represents a value transition from previous to current state."""

    previous: Any
    current: Any


@dataclass(frozen=True)
class TopicEvent:
    """Represents a published event under a specific topic."""

    topic: str
    payload: tuple[Any, ...]
    event_id: str = field(default_factory=lambda: str(uuid4()))
    occurred_at_epoch_seconds: float = field(default_factory=time)
    correlation_id: str | None = None
    source: str | None = None
    headers: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EventPublishRequest:
    """Batch publish request with optional event envelope metadata."""

    topic: str
    payload: tuple[Any, ...] = field(default_factory=tuple)
    event_id: str | None = None
    occurred_at_epoch_seconds: float | None = None
    correlation_id: str | None = None
    source: str | None = None
    headers: dict[str, Any] | None = None
