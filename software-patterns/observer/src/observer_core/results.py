"""Structured delivery result models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HandlerDeliveryResult:
    """Per-handler delivery outcome."""

    observer: str
    success: bool
    attempts: int
    retries: int
    latency_seconds: float
    error: str | None = None


@dataclass(frozen=True)
class DispatchOutcome:
    """Outcome returned by delivery policies."""

    handler_results: tuple[HandlerDeliveryResult, ...]
    errors: tuple[Exception, ...]

    @property
    def failed_handlers(self) -> int:
        return len(self.errors)


@dataclass(frozen=True)
class DeliveryReport:
    """Publisher-facing delivery report for the last dispatch."""

    publisher: str
    topic: str | None
    event_id: str | None
    handler_results: tuple[HandlerDeliveryResult, ...]
    failed_handlers: int
    latency_seconds: float
