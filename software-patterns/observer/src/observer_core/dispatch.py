"""Delivery policies for observer notification."""

from __future__ import annotations

import asyncio
import inspect
import time
from abc import ABC, abstractmethod
from time import perf_counter
from typing import Any, Iterable

try:  # pragma: no cover - import style depends on execution context
    from .contracts import UpdateObserver
    from .results import DispatchOutcome, HandlerDeliveryResult
    from .retry import RetryStrategy
except ImportError:  # pragma: no cover
    from contracts import UpdateObserver
    from results import DispatchOutcome, HandlerDeliveryResult
    from retry import RetryStrategy


def _observer_name(observer: UpdateObserver) -> str:
    return getattr(observer, "name", observer.__class__.__name__)


class DeliveryPolicy(ABC):
    """Strategy interface for event delivery."""

    @abstractmethod
    def dispatch(
        self, observers: Iterable[UpdateObserver], *new_state: Any
    ) -> DispatchOutcome:
        """Deliver updates to observers and return structured outcome."""


class AsyncDeliveryPolicy(ABC):
    """Strategy interface for async event delivery."""

    @abstractmethod
    async def dispatch_async(
        self, observers: Iterable[UpdateObserver], *new_state: Any
    ) -> DispatchOutcome:
        """Asynchronously deliver updates to observers and return structured outcome."""


class SynchronousDeliveryPolicy(DeliveryPolicy):
    """Fail-fast synchronous delivery."""

    def dispatch(
        self, observers: Iterable[UpdateObserver], *new_state: Any
    ) -> DispatchOutcome:
        results: list[HandlerDeliveryResult] = []
        for observer in observers:
            start = perf_counter()
            observer.update(*new_state)
            results.append(
                HandlerDeliveryResult(
                    observer=_observer_name(observer),
                    success=True,
                    attempts=1,
                    retries=0,
                    latency_seconds=perf_counter() - start,
                    error=None,
                )
            )
        return DispatchOutcome(handler_results=tuple(results), errors=())


class SafeSynchronousDeliveryPolicy(DeliveryPolicy):
    """Best-effort synchronous delivery that isolates observer failures."""

    def __init__(self, retry_strategy: RetryStrategy | None = None):
        self._retry_strategy = retry_strategy

    def dispatch(
        self, observers: Iterable[UpdateObserver], *new_state: Any
    ) -> DispatchOutcome:
        errors: list[Exception] = []
        results: list[HandlerDeliveryResult] = []
        for observer in observers:
            attempts = 0
            start = perf_counter()
            while True:
                attempts += 1
                try:
                    observer.update(*new_state)
                    results.append(
                        HandlerDeliveryResult(
                            observer=_observer_name(observer),
                            success=True,
                            attempts=attempts,
                            retries=max(0, attempts - 1),
                            latency_seconds=perf_counter() - start,
                            error=None,
                        )
                    )
                    break
                except Exception as error:  # pragma: no cover - intentionally broad
                    if self._retry_strategy and self._retry_strategy.should_retry(
                        attempt=attempts, error=error
                    ):
                        delay = self._retry_strategy.backoff_seconds(
                            attempt=attempts, error=error
                        )
                        if delay > 0:
                            time.sleep(delay)
                        continue
                    errors.append(error)
                    results.append(
                        HandlerDeliveryResult(
                            observer=_observer_name(observer),
                            success=False,
                            attempts=attempts,
                            retries=max(0, attempts - 1),
                            latency_seconds=perf_counter() - start,
                            error=str(error),
                        )
                    )
                    break
        return DispatchOutcome(handler_results=tuple(results), errors=tuple(errors))


class AsyncIOSafeDeliveryPolicy(AsyncDeliveryPolicy):
    """Best-effort asyncio delivery for sync or async observer handlers."""

    def __init__(
        self,
        retry_strategy: RetryStrategy | None = None,
        max_concurrency: int | None = None,
    ):
        if max_concurrency is not None and max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1")
        self._retry_strategy = retry_strategy
        self._max_concurrency = max_concurrency

    async def dispatch_async(
        self, observers: Iterable[UpdateObserver], *new_state: Any
    ) -> DispatchOutcome:
        observer_list = list(observers)
        errors: list[Exception] = []
        results: list[HandlerDeliveryResult | None] = [None] * len(observer_list)
        semaphore = (
            asyncio.Semaphore(self._max_concurrency)
            if self._max_concurrency
            else None
        )

        async def invoke(index: int, observer: UpdateObserver) -> None:
            if semaphore is None:
                results[index], error = await self._invoke_with_retry(observer, *new_state)
            else:
                async with semaphore:
                    results[index], error = await self._invoke_with_retry(
                        observer, *new_state
                    )
            if error is not None:
                errors.append(error)

        await asyncio.gather(
            *(invoke(index, observer) for index, observer in enumerate(observer_list))
        )
        final_results = tuple(result for result in results if result is not None)
        return DispatchOutcome(handler_results=final_results, errors=tuple(errors))

    async def _invoke_with_retry(
        self, observer: UpdateObserver, *new_state: Any
    ) -> tuple[HandlerDeliveryResult, Exception | None]:
        attempts = 0
        start = perf_counter()
        while True:
            attempts += 1
            try:
                result = observer.update(*new_state)
                if inspect.isawaitable(result):
                    await result
                return (
                    HandlerDeliveryResult(
                        observer=_observer_name(observer),
                        success=True,
                        attempts=attempts,
                        retries=max(0, attempts - 1),
                        latency_seconds=perf_counter() - start,
                        error=None,
                    ),
                    None,
                )
            except Exception as error:  # pragma: no cover - intentionally broad
                if self._retry_strategy and self._retry_strategy.should_retry(
                    attempt=attempts, error=error
                ):
                    delay = self._retry_strategy.backoff_seconds(
                        attempt=attempts, error=error
                    )
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue
                return (
                    HandlerDeliveryResult(
                        observer=_observer_name(observer),
                        success=False,
                        attempts=attempts,
                        retries=max(0, attempts - 1),
                        latency_seconds=perf_counter() - start,
                        error=str(error),
                    ),
                    error,
                )
