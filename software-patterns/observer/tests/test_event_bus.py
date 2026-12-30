from observer_core.contracts import Observer
from observer_core.dispatch import SafeSynchronousDeliveryPolicy
from observer_core.event_bus import ALL_TOPICS, EventBus


class RecordingTopicObserver(Observer):
    def __init__(self, name=None):
        super().__init__(name=name)
        self.received = []

    def update(self, event):
        self.received.append(event)


def test_publish_delivers_only_matching_topic():
    bus = EventBus()
    alpha = RecordingTopicObserver()
    beta = RecordingTopicObserver()

    bus.subscribe("alpha", alpha)
    bus.subscribe("beta", beta)
    bus.publish("alpha", 42)

    assert len(alpha.received) == 1
    assert alpha.received[0].topic == "alpha"
    assert alpha.received[0].payload == (42,)
    assert beta.received == []


def test_publish_delivers_to_wildcard_topic():
    bus = EventBus()
    any_topic = RecordingTopicObserver()

    bus.subscribe(ALL_TOPICS, any_topic)
    bus.publish("orders", "created")

    assert len(any_topic.received) == 1
    assert any_topic.received[0].topic == "orders"
    assert any_topic.received[0].payload == ("created",)


def test_predicate_filter_blocks_non_matching_payload():
    bus = EventBus()
    obs = RecordingTopicObserver()

    bus.subscribe(
        "numbers",
        obs,
        predicate=lambda event: bool(event.payload) and event.payload[0] > 10,
    )
    bus.publish("numbers", 5)
    bus.publish("numbers", 20)

    assert [event.payload for event in obs.received] == [(20,)]


def test_priority_orders_delivery():
    order = []

    class OrderedObserver(Observer):
        def __init__(self, label):
            super().__init__(name=label)
            self.label = label

        def update(self, event):
            order.append(self.label)

    bus = EventBus()
    second = OrderedObserver("second")
    first = OrderedObserver("first")

    bus.subscribe("work", second, priority=20)
    bus.subscribe("work", first, priority=10)
    bus.publish("work", "task")

    assert order == ["first", "second"]


def test_unsubscribe_removes_observer():
    bus = EventBus()
    obs = RecordingTopicObserver()

    bus.subscribe("alpha", obs)
    bus.unsubscribe("alpha", obs)
    bus.publish("alpha", "x")

    assert obs.received == []


def test_safe_policy_collects_errors():
    class FailingObserver(Observer):
        def update(self, event):
            raise RuntimeError("boom")

    bus = EventBus(delivery_policy=SafeSynchronousDeliveryPolicy())
    ok = RecordingTopicObserver()
    bad = FailingObserver()
    bus.subscribe("alpha", ok)
    bus.subscribe("alpha", bad)

    bus.publish("alpha", "x")

    assert len(ok.received) == 1
    assert len(bus.last_dispatch_errors) == 1
