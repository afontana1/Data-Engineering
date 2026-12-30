"""Built-in observability adapters."""

from __future__ import annotations

import logging
from collections import defaultdict

try:  # pragma: no cover - import style depends on execution context
    from .events import TopicEvent
    from .metrics import MetricsHook
    from .middleware import EventMiddleware
except ImportError:  # pragma: no cover
    from events import TopicEvent
    from metrics import MetricsHook
    from middleware import EventMiddleware


class LoggingMiddleware(EventMiddleware):
    """Emit publish lifecycle logs through stdlib logging."""

    def __init__(self, logger: logging.Logger | None = None):
        self._logger = logger or logging.getLogger("observer_core")

    def before_publish(self, event: TopicEvent) -> TopicEvent:
        self._logger.info(
            "event.publish.start topic=%s event_id=%s", event.topic, event.event_id
        )
        return event

    def after_publish(
        self,
        event: TopicEvent,
        *,
        failed_handlers: int,
        latency_seconds: float,
    ) -> None:
        self._logger.info(
            "event.publish.end topic=%s event_id=%s failed_handlers=%s latency=%.6f",
            event.topic,
            event.event_id,
            failed_handlers,
            latency_seconds,
        )


class PrometheusMetricsHook(MetricsHook):
    """Simple Prometheus-text compatible metrics collector."""

    def __init__(self):
        self._published_total = 0
        self._failed_total = 0
        self._latency_sum = 0.0
        self._published_by_topic: dict[str, int] = defaultdict(int)

    def record_publish(
        self,
        *,
        publisher: str,
        observer_count: int,
        failed_handlers: int,
        latency_seconds: float,
        topic: str | None = None,
    ) -> None:
        del publisher, observer_count
        self._published_total += 1
        self._failed_total += failed_handlers
        self._latency_sum += latency_seconds
        if topic is not None:
            self._published_by_topic[topic] += 1

    def render(self) -> str:
        lines = [
            "# HELP observer_publish_total Total published events",
            "# TYPE observer_publish_total counter",
            f"observer_publish_total {self._published_total}",
            "# HELP observer_failed_handlers_total Total failed handler executions",
            "# TYPE observer_failed_handlers_total counter",
            f"observer_failed_handlers_total {self._failed_total}",
            "# HELP observer_publish_latency_seconds_sum Total publish latency seconds",
            "# TYPE observer_publish_latency_seconds_sum counter",
            f"observer_publish_latency_seconds_sum {self._latency_sum}",
        ]
        for topic, value in sorted(self._published_by_topic.items()):
            lines.append(f'observer_publish_topic_total{{topic="{topic}"}} {value}')
        return "\n".join(lines)
