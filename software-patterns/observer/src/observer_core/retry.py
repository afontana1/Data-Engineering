"""Retry strategies for observer delivery failures."""

from __future__ import annotations

from abc import ABC, abstractmethod


class RetryStrategy(ABC):
    """Defines retry and backoff behavior after a failed observer invocation."""

    @abstractmethod
    def should_retry(self, *, attempt: int, error: Exception) -> bool:
        """Return True when another attempt should be made."""

    @abstractmethod
    def backoff_seconds(self, *, attempt: int, error: Exception) -> float:
        """Return backoff delay before the next attempt."""


class MaxAttemptsRetryStrategy(RetryStrategy):
    """Retry up to `max_attempts` with fixed backoff between attempts."""

    def __init__(self, max_attempts: int = 3, backoff_seconds: float = 0.0):
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        if backoff_seconds < 0:
            raise ValueError("backoff_seconds must be >= 0")
        self.max_attempts = max_attempts
        self._backoff_seconds = backoff_seconds

    def should_retry(self, *, attempt: int, error: Exception) -> bool:
        del error
        return attempt < self.max_attempts

    def backoff_seconds(self, *, attempt: int, error: Exception) -> float:
        del attempt, error
        return self._backoff_seconds
