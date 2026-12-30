"""Dead-letter queue models for failed event deliveries."""

from __future__ import annotations

from dataclasses import dataclass

try:  # pragma: no cover - import style depends on execution context
    from .events import TopicEvent
except ImportError:  # pragma: no cover
    from events import TopicEvent


@dataclass(frozen=True)
class DeadLetterRecord:
    """A failed delivery record captured for inspection/replay."""

    event: TopicEvent
    errors: tuple[str, ...]
    failed_at_epoch_seconds: float
