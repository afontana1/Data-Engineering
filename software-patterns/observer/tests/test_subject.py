from observer_core.contracts import Observer
from observer_core.dispatch import SafeSynchronousDeliveryPolicy
from observer_core.observer import Observable
from observer_core.subject import Subject


class RecordingObserver(Observer):
    def __init__(self, name=None):
        super().__init__(name=name)
        self.received = []

    def update(self, *new_state):
        self.received.append(new_state)


def test_subscribe_is_idempotent():
    subject = Subject()
    obs = RecordingObserver()

    subject.subscribe(obs)
    subject.subscribe(obs)

    assert len(subject.observers) == 1


def test_publish_unpacks_variadic_state():
    subject = Subject()
    obs = RecordingObserver()
    subject.subscribe(obs)

    subject.publish(1, 2, 3)

    assert obs.received == [(1, 2, 3)]


def test_observable_compatibility_methods():
    observable = Observable()
    obs = RecordingObserver()
    observable.attach(obs)

    observable.notify("value")
    observable.detach(obs)
    observable.notify("value2")

    assert obs.received == [("value",)]


def test_safe_delivery_policy_isolates_errors():
    class FailingObserver(Observer):
        def update(self, *new_state):
            raise RuntimeError("boom")

    subject = Subject(delivery_policy=SafeSynchronousDeliveryPolicy())
    ok = RecordingObserver()
    failing = FailingObserver()

    subject.subscribe(ok)
    subject.subscribe(failing)

    subject.publish("payload")

    assert ok.received == [("payload",)]
    assert len(subject.last_dispatch_errors) == 1
