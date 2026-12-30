"""Metrics hooks for publisher dispatch flows."""

from __future__ import annotations

from abc import ABC, abstractmethod


class MetricsHook(ABC):
    """Hook interface for publish metrics."""

    @abstractmethod
    def record_publish(
        self,
        *,
        publisher: str,
        observer_count: int,
        failed_handlers: int,
        latency_seconds: float,
        topic: str | None = None,
    ) -> None:
        """Record publish metrics for one dispatch call."""


class InMemoryMetricsHook(MetricsHook):
    """Simple in-memory collector for dispatch metrics."""

    def __init__(self):
        self.published_count = 0
        self.failed_handlers = 0
        self.latencies_seconds: list[float] = []

    @property
    def average_latency_seconds(self) -> float:
        if not self.latencies_seconds:
            return 0.0
        return sum(self.latencies_seconds) / len(self.latencies_seconds)

    def record_publish(
        self,
        *,
        publisher: str,
        observer_count: int,
        failed_handlers: int,
        latency_seconds: float,
        topic: str | None = None,
    ) -> None:
        del publisher, observer_count, topic  # extension points for custom collectors
        self.published_count += 1
        self.failed_handlers += failed_handlers
        self.latencies_seconds.append(latency_seconds)
