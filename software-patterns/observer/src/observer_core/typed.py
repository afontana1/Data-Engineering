"""Typing ergonomics for strongly typed event usage."""

from __future__ import annotations

from typing import Any, Callable, Generic, Protocol, TypeVar, runtime_checkable

try:  # pragma: no cover - import style depends on execution context
    from .event_bus import EventBus, SubscriptionHandle
    from .events import TopicEvent
except ImportError:  # pragma: no cover
    from event_bus import EventBus, SubscriptionHandle
    from events import TopicEvent


TEvent = TypeVar("TEvent")


@runtime_checkable
class TypedObserver(Protocol[TEvent]):
    """Typed observer protocol for a specific event payload type."""

    def update(self, event: TEvent) -> Any:
        """Handle one typed event."""


class TypedTopicBus(Generic[TEvent]):
    """Typed facade over EventBus for one topic stream."""

    def __init__(
        self,
        bus: EventBus,
        topic: str,
        *,
        encode: Callable[[TEvent], tuple[Any, ...]] | None = None,
        decode: Callable[[TopicEvent], TEvent] | None = None,
    ):
        self._bus = bus
        self._topic = topic
        self._encode = encode or (lambda event: (event,))
        self._decode = decode or (lambda event: event.payload[0])  # type: ignore[index]

    def subscribe(
        self,
        observer: TypedObserver[TEvent],
        *,
        priority: int = 100,
        once: bool = False,
        ttl_seconds: float | None = None,
        paused: bool = False,
    ) -> SubscriptionHandle:
        class _Wrapper:
            def __init__(self, target: TypedObserver[TEvent], decoder):
                self._target = target
                self._decoder = decoder

            def update(self, topic_event: TopicEvent):
                return self._target.update(self._decoder(topic_event))

        return self._bus.subscribe(
            self._topic,
            _Wrapper(observer, self._decode),
            priority=priority,
            once=once,
            ttl_seconds=ttl_seconds,
            paused=paused,
        )

    def publish(
        self,
        event: TEvent,
        *,
        event_id: str | None = None,
        correlation_id: str | None = None,
        source: str | None = None,
        headers: dict[str, Any] | None = None,
    ) -> None:
        self._bus.publish(
            self._topic,
            *self._encode(event),
            event_id=event_id,
            correlation_id=correlation_id,
            source=source,
            headers=headers,
        )
