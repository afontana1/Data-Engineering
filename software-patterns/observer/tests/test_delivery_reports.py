import asyncio

from observer_core import (
    AsyncIOSafeDeliveryPolicy,
    EventBus,
    MaxAttemptsRetryStrategy,
    SafeSynchronousDeliveryPolicy,
    Subject,
)


def test_event_bus_last_delivery_report_contains_per_handler_results():
    class OkObserver:
        def update(self, event):
            return None

    class FlakyObserver:
        def __init__(self):
            self.calls = 0

        def update(self, event):
            self.calls += 1
            if self.calls < 2:
                raise RuntimeError("retry once")

    bus = EventBus(
        delivery_policy=SafeSynchronousDeliveryPolicy(
            retry_strategy=MaxAttemptsRetryStrategy(max_attempts=2)
        )
    )
    bus.subscribe("orders.created", OkObserver())
    bus.subscribe("orders.created", FlakyObserver())

    bus.publish("orders.created", 1001, event_id="evt-1001")

    report = bus.last_delivery_report
    assert report is not None
    assert report.topic == "orders.created"
    assert report.event_id == "evt-1001"
    assert report.failed_handlers == 0
    assert report.latency_seconds > 0
    assert len(report.handler_results) == 2
    retries = sorted(result.retries for result in report.handler_results)
    assert retries == [0, 1]
    assert all(result.success for result in report.handler_results)


def test_event_bus_report_includes_failed_handler_details():
    class BadObserver:
        def update(self, event):
            raise RuntimeError("hard fail")

    bus = EventBus(delivery_policy=SafeSynchronousDeliveryPolicy())
    bus.subscribe("x", BadObserver())

    bus.publish("x", 1)

    report = bus.last_delivery_report
    assert report is not None
    assert report.failed_handlers == 1
    assert len(report.handler_results) == 1
    assert report.handler_results[0].success is False
    assert report.handler_results[0].error == "hard fail"
    assert report.handler_results[0].attempts == 1


def test_subject_exposes_last_delivery_report():
    class OkObserver:
        def update(self, *new_state):
            return None

    subject = Subject(delivery_policy=SafeSynchronousDeliveryPolicy())
    subject.subscribe(OkObserver())

    subject.publish("payload")

    report = subject.last_delivery_report
    assert report is not None
    assert report.publisher == "Subject"
    assert report.topic is None
    assert report.event_id is None
    assert report.failed_handlers == 0
    assert len(report.handler_results) == 1


def test_async_policy_populates_delivery_report_with_attempts():
    class AsyncFlakyObserver:
        def __init__(self):
            self.calls = 0

        async def update(self, event):
            self.calls += 1
            if self.calls < 3:
                raise RuntimeError("transient")

    async def run():
        bus = EventBus(
            delivery_policy=AsyncIOSafeDeliveryPolicy(
                retry_strategy=MaxAttemptsRetryStrategy(max_attempts=3)
            )
        )
        bus.subscribe("a", AsyncFlakyObserver())
        await bus.apublish("a", "payload")
        return bus.last_delivery_report

    report = asyncio.run(run())
    assert report is not None
    assert report.failed_handlers == 0
    assert report.handler_results[0].attempts == 3
    assert report.handler_results[0].retries == 2
