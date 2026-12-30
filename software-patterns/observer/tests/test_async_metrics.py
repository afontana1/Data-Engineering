import asyncio

from observer_core.contracts import Observer
from observer_core.dispatch import AsyncIOSafeDeliveryPolicy
from observer_core.event_bus import EventBus
from observer_core.metrics import InMemoryMetricsHook
from observer_core.subject import Subject


class AsyncObserver(Observer):
    def __init__(self):
        super().__init__()
        self.received = []

    async def update(self, event):
        await asyncio.sleep(0.001)
        self.received.append(event)


class SyncObserver(Observer):
    def __init__(self):
        super().__init__()
        self.received = []

    def update(self, *new_state):
        self.received.append(new_state)


def test_event_bus_apublish_with_async_policy_and_metrics():
    hook = InMemoryMetricsHook()
    bus = EventBus(
        delivery_policy=AsyncIOSafeDeliveryPolicy(),
        metrics_hook=hook,
    )
    async_obs = AsyncObserver()
    sync_obs = SyncObserver()

    bus.subscribe("orders", async_obs)
    bus.subscribe("orders", sync_obs)
    asyncio.run(bus.apublish("orders", "created", 1001))

    assert len(async_obs.received) == 1
    assert len(sync_obs.received) == 1
    assert hook.published_count == 1
    assert hook.failed_handlers == 0
    assert len(hook.latencies_seconds) == 1
    assert hook.latencies_seconds[0] > 0


def test_event_bus_sync_publish_rejects_async_policy():
    bus = EventBus(delivery_policy=AsyncIOSafeDeliveryPolicy())
    bus.subscribe("x", SyncObserver())

    try:
        bus.publish("x", "payload")
    except TypeError as error:
        assert "call apublish" in str(error)
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("Expected TypeError when using sync publish with async policy")


def test_subject_apublish_with_async_policy_records_failures():
    class AsyncFailingObserver(Observer):
        async def update(self, *new_state):
            await asyncio.sleep(0)
            raise RuntimeError("failure")

    hook = InMemoryMetricsHook()
    subject = Subject(
        delivery_policy=AsyncIOSafeDeliveryPolicy(),
        metrics_hook=hook,
    )
    ok = SyncObserver()
    bad = AsyncFailingObserver()
    subject.subscribe(ok)
    subject.subscribe(bad)

    asyncio.run(subject.apublish("payload"))

    assert ok.received == [("payload",)]
    assert len(subject.last_dispatch_errors) == 1
    assert hook.published_count == 1
    assert hook.failed_handlers == 1
    assert hook.average_latency_seconds > 0
