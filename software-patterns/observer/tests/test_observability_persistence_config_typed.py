from dataclasses import dataclass
from pathlib import Path

from observer_core import (
    EventBus,
    EventBusConfig,
    EventStoreMiddleware,
    InMemoryEventStore,
    LoggingMiddleware,
    PrometheusMetricsHook,
    SQLiteEventStore,
    TypedTopicBus,
    build_event_bus,
    replay_from_store,
)


def test_prometheus_metrics_hook_renders_text():
    hook = PrometheusMetricsHook()
    bus = EventBus(metrics_hook=hook)

    class Obs:
        def update(self, event):
            return None

    bus.subscribe("orders.created", Obs())
    bus.publish("orders.created", 1)

    text = hook.render()
    assert "observer_publish_total 1" in text
    assert 'observer_publish_topic_total{topic="orders.created"} 1' in text


def test_event_store_middleware_and_replay_from_store():
    store = InMemoryEventStore()
    bus = EventBus(middlewares=[EventStoreMiddleware(store)])
    seen = []

    class Obs:
        def update(self, event):
            seen.append(event.payload)

    bus.subscribe("x", Obs())
    bus.publish("x", 1)
    bus.publish("x", 2)
    assert [event.payload for event in store.list_events()] == [(1,), (2,)]

    replay_bus = EventBus()
    replay_bus.subscribe("x", Obs())
    replayed = replay_from_store(replay_bus, store, topic="x")
    assert replayed == 2


def test_sqlite_event_store_roundtrip(tmp_path: Path):
    db = tmp_path / "events.db"
    store = SQLiteEventStore(str(db))
    bus = EventBus(middlewares=[EventStoreMiddleware(store)])

    class Obs:
        def update(self, event):
            return None

    bus.subscribe("persisted.topic", Obs())
    bus.publish("persisted.topic", 9, correlation_id="c1")

    events = store.list_events(topic="persisted.topic")
    assert len(events) == 1
    assert events[0].payload == (9,)
    assert events[0].correlation_id == "c1"


def test_typed_topic_bus_wraps_event_bus():
    @dataclass(frozen=True)
    class OrderCreated:
        order_id: int

    bus = EventBus()
    typed_bus = TypedTopicBus[OrderCreated](
        bus,
        "orders.created",
        encode=lambda e: (e.order_id,),
        decode=lambda te: OrderCreated(order_id=te.payload[0]),
    )
    seen = []

    class Obs:
        def update(self, event: OrderCreated):
            seen.append(event.order_id)

    typed_bus.subscribe(Obs())
    typed_bus.publish(OrderCreated(order_id=77))
    assert seen == [77]


def test_build_event_bus_from_config():
    config = EventBusConfig(
        async_mode=False,
        safe_mode=True,
        retry_max_attempts=2,
        metrics_backend="prometheus",
        enable_logging_middleware=True,
    )
    bus = build_event_bus(config)
    assert bus is not None
    assert any(isinstance(mw, LoggingMiddleware) for mw in bus._middlewares)
