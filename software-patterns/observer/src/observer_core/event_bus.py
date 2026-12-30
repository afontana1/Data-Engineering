"""Topic-based event bus with filtering and priority dispatch."""

from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatch
from time import perf_counter, time
from typing import Any, Callable, Iterable

try:  # pragma: no cover - import style depends on execution context
    from .contracts import UpdateObserver
    from .dead_letter import DeadLetterRecord
    from .dispatch import (
        AsyncDeliveryPolicy,
        DeliveryPolicy,
        SynchronousDeliveryPolicy,
    )
    from .events import EventPublishRequest, TopicEvent
    from .middleware import EventMiddleware
    from .metrics import MetricsHook
    from .results import DeliveryReport
    from .schema import CallableSchema, EventSchema
except ImportError:  # pragma: no cover
    from contracts import UpdateObserver
    from dead_letter import DeadLetterRecord
    from dispatch import AsyncDeliveryPolicy, DeliveryPolicy, SynchronousDeliveryPolicy
    from events import EventPublishRequest, TopicEvent
    from middleware import EventMiddleware
    from metrics import MetricsHook
    from results import DeliveryReport
    from schema import CallableSchema, EventSchema


ALL_TOPICS = "*"
Predicate = Callable[[TopicEvent], bool]


@dataclass(order=True)
class _Subscription:
    priority: int
    sequence: int
    subscription_id: int
    observer: UpdateObserver = field(compare=False)
    predicate: Predicate | None = field(default=None, compare=False)
    once: bool = field(default=False, compare=False)
    paused: bool = field(default=False, compare=False)
    expires_at_epoch_seconds: float | None = field(default=None, compare=False)


@dataclass(frozen=True)
class SubscriptionHandle:
    """Opaque subscription token that can be managed or removed."""

    id: int
    topic: str
    _unsubscribe: Callable[[int], None] = field(repr=False, compare=False)
    _pause: Callable[[int], None] = field(repr=False, compare=False)
    _resume: Callable[[int], None] = field(repr=False, compare=False)

    def unsubscribe(self) -> None:
        self._unsubscribe(self.id)

    def pause(self) -> None:
        self._pause(self.id)

    def resume(self) -> None:
        self._resume(self.id)


class EventBus:
    """Publish events by topic to ordered, optionally filtered subscribers."""

    def __init__(
        self,
        delivery_policy: DeliveryPolicy | AsyncDeliveryPolicy | None = None,
        metrics_hook: MetricsHook | None = None,
        middlewares: list[EventMiddleware] | None = None,
    ):
        self._delivery_policy = delivery_policy or SynchronousDeliveryPolicy()
        self._metrics_hook = metrics_hook
        self._middlewares = list(middlewares or [])
        self._schemas: dict[str, EventSchema] = {}
        self._subscriptions: dict[str, list[_Subscription]] = {}
        self._sequence = 0
        self._subscription_sequence = 0
        self._last_dispatch_errors: list[Exception] = []
        self._last_delivery_report: DeliveryReport | None = None
        self._dead_letters: list[DeadLetterRecord] = []

    @property
    def last_dispatch_errors(self) -> tuple[Exception, ...]:
        return tuple(self._last_dispatch_errors)

    @property
    def last_delivery_report(self) -> DeliveryReport | None:
        return self._last_delivery_report

    @property
    def dead_letters(self) -> tuple[DeadLetterRecord, ...]:
        return tuple(self._dead_letters)

    def subscribe(
        self,
        topic: str,
        observer: UpdateObserver,
        *,
        priority: int = 100,
        predicate: Predicate | None = None,
        once: bool = False,
        ttl_seconds: float | None = None,
        paused: bool = False,
    ) -> SubscriptionHandle:
        if not isinstance(observer, UpdateObserver):
            raise TypeError("observer must implement update(*new_state)")
        if not topic:
            raise ValueError("topic must be a non-empty string")
        if ttl_seconds is not None and ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0")

        items = self._subscriptions.setdefault(topic, [])
        existing_ids = [item.subscription_id for item in items if item.observer is observer]
        for existing_id in existing_ids:
            self._unsubscribe_by_id(existing_id)

        subscription_id = self._subscription_sequence
        expires = None if ttl_seconds is None else (time() + ttl_seconds)
        items.append(
            _Subscription(
                priority=priority,
                sequence=self._sequence,
                subscription_id=subscription_id,
                observer=observer,
                predicate=predicate,
                once=once,
                paused=paused,
                expires_at_epoch_seconds=expires,
            )
        )
        self._sequence += 1
        self._subscription_sequence += 1
        items.sort()
        return SubscriptionHandle(
            id=subscription_id,
            topic=topic,
            _unsubscribe=self._unsubscribe_by_id,
            _pause=self._pause_by_id,
            _resume=self._resume_by_id,
        )

    def unsubscribe(self, topic: str, observer: UpdateObserver) -> None:
        items = self._subscriptions.get(topic)
        if not items:
            return
        items[:] = [item for item in items if item.observer is not observer]
        if not items:
            self._subscriptions.pop(topic, None)

    def unsubscribe_handle(self, handle: SubscriptionHandle) -> None:
        self._unsubscribe_by_id(handle.id)

    def pause_subscription(self, handle: SubscriptionHandle) -> None:
        self._pause_by_id(handle.id)

    def resume_subscription(self, handle: SubscriptionHandle) -> None:
        self._resume_by_id(handle.id)

    def register_schema(
        self, topic: str, schema: EventSchema | Callable[[TopicEvent], bool | None]
    ) -> None:
        if not topic:
            raise ValueError("topic must be a non-empty string")
        if isinstance(schema, EventSchema):
            self._schemas[topic] = schema
            return
        self._schemas[topic] = CallableSchema(schema)

    def add_middleware(self, middleware: EventMiddleware) -> None:
        self._middlewares.append(middleware)

    def clear_dead_letters(self) -> None:
        self._dead_letters.clear()

    def replay_dead_letters(
        self, *, topic: str | None = None, clear_replayed: bool = True
    ) -> int:
        replayed = 0
        remaining: list[DeadLetterRecord] = []
        original_records = tuple(self._dead_letters)
        for record in original_records:
            if topic is not None and record.event.topic != topic:
                remaining.append(record)
                continue
            self.publish(
                record.event.topic,
                *record.event.payload,
                event_id=record.event.event_id,
                occurred_at_epoch_seconds=record.event.occurred_at_epoch_seconds,
                correlation_id=record.event.correlation_id,
                source=record.event.source,
                headers=record.event.headers,
            )
            replayed += 1
            if not clear_replayed:
                remaining.append(record)
        if clear_replayed:
            self._dead_letters = remaining
        else:
            new_records = self._dead_letters[len(original_records) :]
            self._dead_letters = remaining + new_records
        return replayed

    def publish(
        self,
        topic: str,
        *payload: Any,
        event_id: str | None = None,
        occurred_at_epoch_seconds: float | None = None,
        correlation_id: str | None = None,
        source: str | None = None,
        headers: dict[str, Any] | None = None,
    ) -> None:
        if isinstance(self._delivery_policy, AsyncDeliveryPolicy):
            raise TypeError(
                "AsyncDeliveryPolicy configured; call apublish(...) from an asyncio context"
            )

        event = self._build_event(
            topic,
            payload,
            event_id=event_id,
            occurred_at_epoch_seconds=occurred_at_epoch_seconds,
            correlation_id=correlation_id,
            source=source,
            headers=headers,
        )
        event = self._run_before_publish(event)
        self._validate_schema(event)
        active_subs = self._select_active_subscriptions(event)
        observers = [sub.observer for sub in active_subs]

        start = perf_counter()
        try:
            outcome = self._delivery_policy.dispatch(observers, event)
            self._last_dispatch_errors = list(outcome.errors)
        except Exception as error:
            self._last_dispatch_errors = [error]
            self._last_delivery_report = DeliveryReport(
                publisher=self.__class__.__name__,
                topic=event.topic,
                event_id=event.event_id,
                handler_results=(),
                failed_handlers=1,
                latency_seconds=perf_counter() - start,
            )
            self._capture_dead_letter(event, self._last_dispatch_errors)
            raise
        finally:
            self._finalize_once_subscriptions(active_subs)

        latency_seconds = perf_counter() - start
        self._last_delivery_report = DeliveryReport(
            publisher=self.__class__.__name__,
            topic=event.topic,
            event_id=event.event_id,
            handler_results=outcome.handler_results,
            failed_handlers=len(outcome.errors),
            latency_seconds=latency_seconds,
        )
        if self._last_dispatch_errors:
            self._capture_dead_letter(event, self._last_dispatch_errors)
        self._run_after_publish(
            event,
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )
        self._record_metrics(
            topic=event.topic,
            observer_count=len(observers),
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )

    async def apublish(
        self,
        topic: str,
        *payload: Any,
        event_id: str | None = None,
        occurred_at_epoch_seconds: float | None = None,
        correlation_id: str | None = None,
        source: str | None = None,
        headers: dict[str, Any] | None = None,
    ) -> None:
        event = self._build_event(
            topic,
            payload,
            event_id=event_id,
            occurred_at_epoch_seconds=occurred_at_epoch_seconds,
            correlation_id=correlation_id,
            source=source,
            headers=headers,
        )
        event = await self._arun_before_publish(event)
        self._validate_schema(event)
        active_subs = self._select_active_subscriptions(event)
        observers = [sub.observer for sub in active_subs]

        start = perf_counter()
        try:
            if isinstance(self._delivery_policy, AsyncDeliveryPolicy):
                outcome = await self._delivery_policy.dispatch_async(
                    observers, event
                )
            else:
                outcome = self._delivery_policy.dispatch(observers, event)
            self._last_dispatch_errors = list(outcome.errors)
        except Exception as error:
            self._last_dispatch_errors = [error]
            self._last_delivery_report = DeliveryReport(
                publisher=self.__class__.__name__,
                topic=event.topic,
                event_id=event.event_id,
                handler_results=(),
                failed_handlers=1,
                latency_seconds=perf_counter() - start,
            )
            self._capture_dead_letter(event, self._last_dispatch_errors)
            raise
        finally:
            self._finalize_once_subscriptions(active_subs)

        latency_seconds = perf_counter() - start
        self._last_delivery_report = DeliveryReport(
            publisher=self.__class__.__name__,
            topic=event.topic,
            event_id=event.event_id,
            handler_results=outcome.handler_results,
            failed_handlers=len(outcome.errors),
            latency_seconds=latency_seconds,
        )
        if self._last_dispatch_errors:
            self._capture_dead_letter(event, self._last_dispatch_errors)
        await self._arun_after_publish(
            event,
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )
        self._record_metrics(
            topic=event.topic,
            observer_count=len(observers),
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )

    def publish_many(
        self,
        requests: Iterable[EventPublishRequest],
        *,
        raise_on_error: bool = False,
    ) -> tuple[DeliveryReport, ...]:
        reports: list[DeliveryReport] = []
        for request in requests:
            try:
                self.publish(
                    request.topic,
                    *request.payload,
                    event_id=request.event_id,
                    occurred_at_epoch_seconds=request.occurred_at_epoch_seconds,
                    correlation_id=request.correlation_id,
                    source=request.source,
                    headers=request.headers,
                )
            except Exception:
                if self._last_delivery_report is not None:
                    reports.append(self._last_delivery_report)
                if raise_on_error:
                    raise
            else:
                if self._last_delivery_report is not None:
                    reports.append(self._last_delivery_report)
        return tuple(reports)

    async def apublish_many(
        self,
        requests: Iterable[EventPublishRequest],
        *,
        raise_on_error: bool = False,
    ) -> tuple[DeliveryReport, ...]:
        reports: list[DeliveryReport] = []
        for request in requests:
            try:
                await self.apublish(
                    request.topic,
                    *request.payload,
                    event_id=request.event_id,
                    occurred_at_epoch_seconds=request.occurred_at_epoch_seconds,
                    correlation_id=request.correlation_id,
                    source=request.source,
                    headers=request.headers,
                )
            except Exception:
                if self._last_delivery_report is not None:
                    reports.append(self._last_delivery_report)
                if raise_on_error:
                    raise
            else:
                if self._last_delivery_report is not None:
                    reports.append(self._last_delivery_report)
        return tuple(reports)

    def _iter_matching_subscriptions(self, topic: str) -> list[_Subscription]:
        matched: list[_Subscription] = []
        now = time()
        for pattern, items in self._subscriptions.items():
            if pattern != ALL_TOPICS and not fnmatch(topic, pattern):
                continue
            active: list[_Subscription] = []
            for item in items:
                expired = (
                    item.expires_at_epoch_seconds is not None
                    and item.expires_at_epoch_seconds <= now
                )
                if not expired:
                    active.append(item)
            if len(active) != len(items):
                self._subscriptions[pattern] = active
            matched.extend(active)
        return sorted(matched)

    def _select_active_subscriptions(self, event: TopicEvent) -> list[_Subscription]:
        selected: list[_Subscription] = []
        for sub in self._iter_matching_subscriptions(event.topic):
            if sub.paused:
                continue
            if sub.predicate is None or sub.predicate(event):
                selected.append(sub)
        return selected

    def _finalize_once_subscriptions(self, subscriptions: list[_Subscription]) -> None:
        for sub in subscriptions:
            if sub.once:
                self._unsubscribe_by_id(sub.subscription_id)

    def _unsubscribe_by_id(self, subscription_id: int) -> None:
        for topic in tuple(self._subscriptions.keys()):
            items = self._subscriptions[topic]
            items[:] = [item for item in items if item.subscription_id != subscription_id]
            if not items:
                self._subscriptions.pop(topic, None)

    def _pause_by_id(self, subscription_id: int) -> None:
        self._set_paused(subscription_id, paused=True)

    def _resume_by_id(self, subscription_id: int) -> None:
        self._set_paused(subscription_id, paused=False)

    def _set_paused(self, subscription_id: int, *, paused: bool) -> None:
        for topic, items in self._subscriptions.items():
            for idx, item in enumerate(items):
                if item.subscription_id == subscription_id:
                    items[idx] = _Subscription(
                        priority=item.priority,
                        sequence=item.sequence,
                        subscription_id=item.subscription_id,
                        observer=item.observer,
                        predicate=item.predicate,
                        once=item.once,
                        paused=paused,
                        expires_at_epoch_seconds=item.expires_at_epoch_seconds,
                    )
                    return

    def _capture_dead_letter(self, event: TopicEvent, errors: list[Exception]) -> None:
        self._dead_letters.append(
            DeadLetterRecord(
                event=event,
                errors=tuple(str(error) for error in errors),
                failed_at_epoch_seconds=time(),
            )
        )

    def _build_event(
        self,
        topic: str,
        payload: tuple[Any, ...],
        *,
        event_id: str | None = None,
        occurred_at_epoch_seconds: float | None = None,
        correlation_id: str | None = None,
        source: str | None = None,
        headers: dict[str, Any] | None = None,
    ) -> TopicEvent:
        kwargs: dict[str, Any] = {
            "topic": topic,
            "payload": payload,
            "correlation_id": correlation_id,
            "source": source,
            "headers": dict(headers or {}),
        }
        if event_id is not None:
            kwargs["event_id"] = event_id
        if occurred_at_epoch_seconds is not None:
            kwargs["occurred_at_epoch_seconds"] = occurred_at_epoch_seconds
        return TopicEvent(**kwargs)

    def _validate_schema(self, event: TopicEvent) -> None:
        schema = self._schemas.get(event.topic)
        if schema is not None:
            schema.validate(event)

    def _run_before_publish(self, event: TopicEvent) -> TopicEvent:
        current = event
        for middleware in self._middlewares:
            current = middleware.before_publish(current)
        return current

    async def _arun_before_publish(self, event: TopicEvent) -> TopicEvent:
        current = event
        for middleware in self._middlewares:
            current = await middleware.abefore_publish(current)
        return current

    def _run_after_publish(
        self, event: TopicEvent, *, failed_handlers: int, latency_seconds: float
    ) -> None:
        for middleware in self._middlewares:
            middleware.after_publish(
                event,
                failed_handlers=failed_handlers,
                latency_seconds=latency_seconds,
            )

    async def _arun_after_publish(
        self, event: TopicEvent, *, failed_handlers: int, latency_seconds: float
    ) -> None:
        for middleware in self._middlewares:
            await middleware.aafter_publish(
                event,
                failed_handlers=failed_handlers,
                latency_seconds=latency_seconds,
            )

    def _record_metrics(
        self,
        *,
        topic: str,
        observer_count: int,
        failed_handlers: int,
        latency_seconds: float,
    ) -> None:
        if self._metrics_hook is None:
            return
        self._metrics_hook.record_publish(
            publisher=self.__class__.__name__,
            topic=topic,
            observer_count=observer_count,
            failed_handlers=failed_handlers,
            latency_seconds=latency_seconds,
        )
