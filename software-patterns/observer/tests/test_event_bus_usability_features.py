import time

from observer_core import EventBus, SafeSynchronousDeliveryPolicy


class RecordingObserver:
    def __init__(self):
        self.received = []

    def update(self, event):
        self.received.append((event.topic, event.payload))


def test_pattern_topics_match_wildcards():
    bus = EventBus()
    obs = RecordingObserver()

    bus.subscribe("orders.*", obs)
    bus.publish("orders.created", 101)
    bus.publish("orders.cancelled", 102)
    bus.publish("users.created", 103)

    assert obs.received == [
        ("orders.created", (101,)),
        ("orders.cancelled", (102,)),
    ]


def test_subscription_lifecycle_once_pause_resume_ttl():
    bus = EventBus()
    once_obs = RecordingObserver()
    paused_obs = RecordingObserver()
    ttl_obs = RecordingObserver()

    bus.subscribe("alpha", once_obs, once=True)
    paused_handle = bus.subscribe("alpha", paused_obs, paused=True)
    bus.subscribe("alpha", ttl_obs, ttl_seconds=0.01)

    bus.publish("alpha", 1)
    paused_handle.resume()
    time.sleep(0.02)
    bus.publish("alpha", 2)

    assert once_obs.received == [("alpha", (1,))]
    assert paused_obs.received == [("alpha", (2,))]
    assert ttl_obs.received == [("alpha", (1,))]


def test_dead_letter_queue_captures_and_replays_failures():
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
    bus.publish("payments.failed", 500)

    assert len(bus.dead_letters) == 1
    assert bus.dead_letters[0].event.topic == "payments.failed"
    assert "boom" in bus.dead_letters[0].errors[0]

    bad.fail = False
    replayed = bus.replay_dead_letters(topic="payments.failed")
    assert replayed == 1
    assert bus.dead_letters == ()
    assert good.received == [
        ("payments.failed", (500,)),
        ("payments.failed", (500,)),
    ]


def test_replay_dead_letters_keeps_records_when_requested():
    class AlwaysFailingObserver:
        def update(self, event):
            raise RuntimeError("fail")

    bus = EventBus(delivery_policy=SafeSynchronousDeliveryPolicy())
    bus.subscribe("x", AlwaysFailingObserver())
    bus.publish("x", 1)

    replayed = bus.replay_dead_letters(clear_replayed=False)

    assert replayed == 1
    assert len(bus.dead_letters) >= 2
