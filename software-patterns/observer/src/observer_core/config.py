"""Config-driven EventBus construction."""

from __future__ import annotations

from dataclasses import dataclass

try:  # pragma: no cover - import style depends on execution context
    from .dispatch import (
        AsyncIOSafeDeliveryPolicy,
        SafeSynchronousDeliveryPolicy,
        SynchronousDeliveryPolicy,
    )
    from .event_bus import EventBus
    from .metrics import InMemoryMetricsHook
    from .observability import LoggingMiddleware, PrometheusMetricsHook
    from .retry import MaxAttemptsRetryStrategy
except ImportError:  # pragma: no cover
    from dispatch import (
        AsyncIOSafeDeliveryPolicy,
        SafeSynchronousDeliveryPolicy,
        SynchronousDeliveryPolicy,
    )
    from event_bus import EventBus
    from metrics import InMemoryMetricsHook
    from observability import LoggingMiddleware, PrometheusMetricsHook
    from retry import MaxAttemptsRetryStrategy


@dataclass(frozen=True)
class EventBusConfig:
    """Declarative EventBus configuration."""

    async_mode: bool = False
    safe_mode: bool = True
    retry_max_attempts: int | None = None
    retry_backoff_seconds: float = 0.0
    max_concurrency: int | None = None
    metrics_backend: str = "none"  # none|memory|prometheus
    enable_logging_middleware: bool = False


def build_event_bus(config: EventBusConfig) -> EventBus:
    """Build an EventBus from declarative config."""

    retry_strategy = None
    if config.retry_max_attempts is not None:
        retry_strategy = MaxAttemptsRetryStrategy(
            max_attempts=config.retry_max_attempts,
            backoff_seconds=config.retry_backoff_seconds,
        )

    if config.async_mode:
        delivery_policy = AsyncIOSafeDeliveryPolicy(
            retry_strategy=retry_strategy,
            max_concurrency=config.max_concurrency,
        )
    elif config.safe_mode:
        delivery_policy = SafeSynchronousDeliveryPolicy(retry_strategy=retry_strategy)
    else:
        delivery_policy = SynchronousDeliveryPolicy()

    if config.metrics_backend == "none":
        metrics_hook = None
    elif config.metrics_backend == "memory":
        metrics_hook = InMemoryMetricsHook()
    elif config.metrics_backend == "prometheus":
        metrics_hook = PrometheusMetricsHook()
    else:
        raise ValueError("metrics_backend must be one of: none, memory, prometheus")

    middlewares = []
    if config.enable_logging_middleware:
        middlewares.append(LoggingMiddleware())

    return EventBus(
        delivery_policy=delivery_policy,
        metrics_hook=metrics_hook,
        middlewares=middlewares,
    )
