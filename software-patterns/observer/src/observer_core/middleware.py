"""Middleware hooks for event publishing pipelines."""

from __future__ import annotations

from abc import ABC

try:  # pragma: no cover - import style depends on execution context
    from .events import TopicEvent
except ImportError:  # pragma: no cover
    from events import TopicEvent


class EventMiddleware(ABC):
    """Base middleware with sync and async hooks."""

    def before_publish(self, event: TopicEvent) -> TopicEvent:
        return event

    def after_publish(
        self,
        event: TopicEvent,
        *,
        failed_handlers: int,
        latency_seconds: float,
    ) -> None:
        del event, failed_handlers, latency_seconds

    async def abefore_publish(self, event: TopicEvent) -> TopicEvent:
        return self.before_publish(event)

    async def aafter_publish(
        self,
        event: TopicEvent,
        *,
        failed_handlers: int,
        latency_seconds: float,
    ) -> None:
        self.after_publish(
            event,
            failed_handlers=failed_handlers,
            latency_seconds=latency_seconds,
        )
