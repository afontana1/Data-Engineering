from observer_core import EventBus, SafeSynchronousDeliveryPolicy


class RecordingObserver:
    def __init__(self):
        self.events = []

    def update(self, event):
        self.events.append(event)


def test_publish_adds_default_event_envelope_metadata():
    bus = EventBus()
    obs = RecordingObserver()
    bus.subscribe("orders.created", obs)

    bus.publish("orders.created", 123)

    event = obs.events[0]
    assert event.topic == "orders.created"
    assert event.payload == (123,)
    assert isinstance(event.event_id, str) and event.event_id
    assert event.occurred_at_epoch_seconds > 0
    assert event.correlation_id is None
    assert event.source is None
    assert event.headers == {}


def test_publish_accepts_custom_event_envelope_metadata():
    bus = EventBus()
    obs = RecordingObserver()
    bus.subscribe("orders.created", obs)

    bus.publish(
        "orders.created",
        123,
        event_id="evt-1",
        occurred_at_epoch_seconds=111.5,
        correlation_id="corr-1",
        source="checkout-service",
        headers={"tenant": "acme"},
    )

    event = obs.events[0]
    assert event.event_id == "evt-1"
    assert event.occurred_at_epoch_seconds == 111.5
    assert event.correlation_id == "corr-1"
    assert event.source == "checkout-service"
    assert event.headers == {"tenant": "acme"}


def test_dead_letter_replay_preserves_envelope_metadata():
    class FailingObserver:
        def __init__(self):
            self.fail = True

        def update(self, event):
            if self.fail:
                raise RuntimeError("boom")

    bus = EventBus(delivery_policy=SafeSynchronousDeliveryPolicy())
    good = RecordingObserver()
    bad = FailingObserver()
    bus.subscribe("payments.failed", good)
    bus.subscribe("payments.failed", bad)

    bus.publish(
        "payments.failed",
        500,
        event_id="evt-500",
        correlation_id="corr-500",
        source="payment-gateway",
    )
    bad.fail = False
    bus.replay_dead_letters(topic="payments.failed")

    assert len(good.events) == 2
    first, replayed = good.events
    assert first.event_id == "evt-500"
    assert replayed.event_id == "evt-500"
    assert replayed.correlation_id == "corr-500"
    assert replayed.source == "payment-gateway"
