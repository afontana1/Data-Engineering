#!/usr/bin/env python

"""Backward-compatible facade for observer pattern primitives."""

from __future__ import annotations

try:  # pragma: no cover - import style depends on execution context
    from .contracts import Observer
    from .subject import Subject
except ImportError:  # pragma: no cover
    from contracts import Observer
    from subject import Subject


class Observable(Subject):
    """Compatibility wrapper exposing attach/detach/notify names."""

    def attach(self, observer: Observer) -> None:
        self.subscribe(observer)

    def detach(self, observer: Observer) -> None:
        self.unsubscribe(observer)

    def notify(self, *new_state: object) -> None:
        self.publish(*new_state)


if __name__ == "__main__":
    class NewValueSubscriber(Observer):
        def update(self, new_value):
            print(f"{self.name} received new value: {new_value}")

    class NewValuePublisher(Observable):
        def __init__(self):
            super().__init__()
            self._value = 0

        @property
        def value(self):
            return self._value

        @value.setter
        def value(self, value):
            self._value = value
            print(f"New value: {value}")
            self.notify(value)

    publisher = NewValuePublisher()
    listener = NewValueSubscriber()
    listener2 = NewValueSubscriber()
    publisher.attach(listener)
    publisher.attach(listener)  # ignored by set semantics
    publisher.attach(listener2)
    publisher.value = 5
    publisher.detach(listener)
    publisher.value = 6
    publisher.detach(listener2)
    publisher.value = 7
