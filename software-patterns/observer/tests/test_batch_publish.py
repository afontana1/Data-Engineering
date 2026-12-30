import asyncio

import pytest

from observer_core import (
    AsyncIOSafeDeliveryPolicy,
    EventBus,
    EventPublishRequest,
    SynchronousDeliveryPolicy,
)


class RecordingObserver:
    def __init__(self):
        self.events = []

    def update(self, event):
        self.events.append(event)


def test_publish_many_returns_per_event_reports():
    bus = EventBus()
    obs = RecordingObserver()
    bus.subscribe("orders.*", obs)

    reports = bus.publish_many(
        [
            EventPublishRequest(topic="orders.created", payload=(1,), event_id="evt-1"),
            EventPublishRequest(topic="orders.updated", payload=(2,), event_id="evt-2"),
        ]
    )

    assert len(reports) == 2
    assert [report.event_id for report in reports] == ["evt-1", "evt-2"]
    assert [report.topic for report in reports] == ["orders.created", "orders.updated"]
    assert [event.payload for event in obs.events] == [(1,), (2,)]


def test_publish_many_can_continue_on_fail_fast_errors():
    class FailingObserver:
        def update(self, event):
            if event.topic == "orders.bad":
                raise RuntimeError("boom")

    bus = EventBus(delivery_policy=SynchronousDeliveryPolicy())
    bus.subscribe("orders.*", FailingObserver())

    reports = bus.publish_many(
        [
            EventPublishRequest(topic="orders.ok", payload=(1,)),
            EventPublishRequest(topic="orders.bad", payload=(2,)),
            EventPublishRequest(topic="orders.ok2", payload=(3,)),
        ],
        raise_on_error=False,
    )

    assert len(reports) == 3
    assert reports[1].failed_handlers == 1


def test_publish_many_can_raise_on_first_error():
    class FailingObserver:
        def update(self, event):
            raise RuntimeError("boom")

    bus = EventBus(delivery_policy=SynchronousDeliveryPolicy())
    bus.subscribe("orders.*", FailingObserver())

    with pytest.raises(RuntimeError):
        bus.publish_many(
            [EventPublishRequest(topic="orders.bad", payload=(1,))],
            raise_on_error=True,
        )


def test_apublish_many_returns_per_event_reports():
    class AsyncObserver:
        async def update(self, event):
            await asyncio.sleep(0.001)

    async def run():
        bus = EventBus(delivery_policy=AsyncIOSafeDeliveryPolicy())
        bus.subscribe("jobs.*", AsyncObserver())
        return await bus.apublish_many(
            [
                EventPublishRequest(topic="jobs.started", payload=("a",)),
                EventPublishRequest(topic="jobs.finished", payload=("b",)),
            ]
        )

    reports = asyncio.run(run())
    assert len(reports) == 2
    assert [report.failed_handlers for report in reports] == [0, 0]
