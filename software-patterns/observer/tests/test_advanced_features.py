import asyncio

import pytest

from observer_core import (
    AsyncIOSafeDeliveryPolicy,
    EventBus,
    EventMiddleware,
    MaxAttemptsRetryStrategy,
    SafeSynchronousDeliveryPolicy,
    Subject,
    TuplePayloadSchema,
)


class FlakyObserver:
    def __init__(self, fail_times: int):
        self.fail_times = fail_times
        self.calls = 0

    def update(self, *new_state):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("transient")


def test_sync_retry_strategy_succeeds_before_exhaustion():
    observer = FlakyObserver(fail_times=2)
    policy = SafeSynchronousDeliveryPolicy(
        retry_strategy=MaxAttemptsRetryStrategy(max_attempts=3)
    )
    subject = Subject(delivery_policy=policy)
    subject.subscribe(observer)

    subject.publish("payload")

    assert observer.calls == 3
    assert subject.last_dispatch_errors == ()


def test_sync_retry_strategy_records_error_when_exhausted():
    observer = FlakyObserver(fail_times=3)
    policy = SafeSynchronousDeliveryPolicy(
        retry_strategy=MaxAttemptsRetryStrategy(max_attempts=2)
    )
    subject = Subject(delivery_policy=policy)
    subject.subscribe(observer)

    subject.publish("payload")

    assert observer.calls == 2
    assert len(subject.last_dispatch_errors) == 1


def test_event_bus_middleware_pipeline_and_schema_validation():
    class RewriteMiddleware(EventMiddleware):
        def before_publish(self, event):
            return type(event)(topic="normalized.orders", payload=event.payload + ("mw",))

        def after_publish(self, event, *, failed_handlers, latency_seconds):
            self.after_args = (event.topic, failed_handlers, latency_seconds > 0)

    middleware = RewriteMiddleware()
    bus = EventBus(middlewares=[middleware])
    received = []

    class RecordingObserver:
        def update(self, event):
            received.append((event.topic, event.payload))

    bus.register_schema("normalized.orders", TuplePayloadSchema(int, str))
    bus.subscribe("normalized.orders", RecordingObserver())
    bus.publish("raw.orders", 7)

    assert received == [("normalized.orders", (7, "mw"))]
    assert middleware.after_args[0] == "normalized.orders"
    assert middleware.after_args[1] == 0
    assert middleware.after_args[2] is True

    with pytest.raises(ValueError):
        bus.publish("raw.orders", "bad")


def test_subscription_handles_for_event_bus_and_subject():
    bus = EventBus()
    subject = Subject()
    seen = []

    class BusObserver:
        def update(self, event):
            seen.append(event.payload)

    class SubjectObserver:
        def update(self, *new_state):
            seen.append(new_state)

    bus_handle = bus.subscribe("alpha", BusObserver())
    subject_handle = subject.subscribe(SubjectObserver())
    bus.publish("alpha", 1)
    subject.publish(2)

    bus_handle.unsubscribe()
    subject_handle.unsubscribe()
    bus.publish("alpha", 3)
    subject.publish(4)

    assert seen == [(1,), (2,)]


def test_async_bounded_concurrency_limit_is_respected():
    in_flight = 0
    max_seen = 0
    lock = asyncio.Lock()

    class SlowObserver:
        async def update(self, event):
            nonlocal in_flight, max_seen
            async with lock:
                in_flight += 1
                max_seen = max(max_seen, in_flight)
            await asyncio.sleep(0.01)
            async with lock:
                in_flight -= 1

    async def run():
        bus = EventBus(
            delivery_policy=AsyncIOSafeDeliveryPolicy(max_concurrency=2),
        )
        for _ in range(6):
            bus.subscribe("bounded", SlowObserver())
        await bus.apublish("bounded", "x")

    asyncio.run(run())

    assert max_seen <= 2
