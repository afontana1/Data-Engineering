"""Observable subject implementation."""

from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Callable

try:  # pragma: no cover - import style depends on execution context
    from .contracts import UpdateObserver
    from .dispatch import AsyncDeliveryPolicy, DeliveryPolicy, SynchronousDeliveryPolicy
    from .metrics import MetricsHook
    from .results import DeliveryReport
except ImportError:  # pragma: no cover
    from contracts import UpdateObserver
    from dispatch import AsyncDeliveryPolicy, DeliveryPolicy, SynchronousDeliveryPolicy
    from metrics import MetricsHook
    from results import DeliveryReport


@dataclass(frozen=True)
class SubjectSubscriptionHandle:
    """Opaque subscription token for Subject observers."""

    observer: UpdateObserver
    _unsubscribe: Callable[[UpdateObserver], None] = field(repr=False, compare=False)

    def unsubscribe(self) -> None:
        self._unsubscribe(self.observer)


class Subject:
    """One-to-many publisher with pluggable delivery strategy."""

    def __init__(
        self,
        name: str | None = None,
        delivery_policy: DeliveryPolicy | AsyncDeliveryPolicy | None = None,
        metrics_hook: MetricsHook | None = None,
    ):
        self.name = name if name else self.__class__.__name__
        self._observers: set[UpdateObserver] = set()
        self._delivery_policy = delivery_policy or SynchronousDeliveryPolicy()
        self._metrics_hook = metrics_hook
        self._last_dispatch_errors: list[Exception] = []
        self._last_delivery_report: DeliveryReport | None = None

    @property
    def observers(self) -> tuple[UpdateObserver, ...]:
        return tuple(self._observers)

    @property
    def last_dispatch_errors(self) -> tuple[Exception, ...]:
        return tuple(self._last_dispatch_errors)

    @property
    def last_delivery_report(self) -> DeliveryReport | None:
        return self._last_delivery_report

    def subscribe(self, observer: UpdateObserver) -> SubjectSubscriptionHandle:
        if not isinstance(observer, UpdateObserver):
            raise TypeError("observer must implement update(*new_state)")
        self._observers.add(observer)
        return SubjectSubscriptionHandle(observer=observer, _unsubscribe=self.unsubscribe)

    def unsubscribe(self, observer: UpdateObserver) -> None:
        self._observers.discard(observer)

    def unsubscribe_handle(self, handle: SubjectSubscriptionHandle) -> None:
        self.unsubscribe(handle.observer)

    def publish(self, *new_state: Any) -> None:
        if isinstance(self._delivery_policy, AsyncDeliveryPolicy):
            raise TypeError(
                "AsyncDeliveryPolicy configured; call apublish(...) from an asyncio context"
            )

        snapshot = tuple(self._observers)
        start = perf_counter()
        outcome = self._delivery_policy.dispatch(snapshot, *new_state)
        self._last_dispatch_errors = list(outcome.errors)
        latency_seconds = perf_counter() - start
        self._last_delivery_report = DeliveryReport(
            publisher=self.name,
            topic=None,
            event_id=None,
            handler_results=outcome.handler_results,
            failed_handlers=len(outcome.errors),
            latency_seconds=latency_seconds,
        )
        self._record_metrics(
            observer_count=len(snapshot),
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )

    async def apublish(self, *new_state: Any) -> None:
        snapshot = tuple(self._observers)
        start = perf_counter()
        if isinstance(self._delivery_policy, AsyncDeliveryPolicy):
            outcome = await self._delivery_policy.dispatch_async(
                snapshot, *new_state
            )
        else:
            outcome = self._delivery_policy.dispatch(
                snapshot, *new_state
            )
        self._last_dispatch_errors = list(outcome.errors)
        latency_seconds = perf_counter() - start
        self._last_delivery_report = DeliveryReport(
            publisher=self.name,
            topic=None,
            event_id=None,
            handler_results=outcome.handler_results,
            failed_handlers=len(outcome.errors),
            latency_seconds=latency_seconds,
        )
        self._record_metrics(
            observer_count=len(snapshot),
            failed_handlers=len(self._last_dispatch_errors),
            latency_seconds=latency_seconds,
        )

    def _record_metrics(
        self, *, observer_count: int, failed_handlers: int, latency_seconds: float
    ) -> None:
        if self._metrics_hook is None:
            return
        self._metrics_hook.record_publish(
            publisher=self.name,
            observer_count=observer_count,
            failed_handlers=failed_handlers,
            latency_seconds=latency_seconds,
        )
