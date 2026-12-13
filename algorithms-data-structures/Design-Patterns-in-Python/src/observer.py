"""Publish events to listeners through a small protocol."""

from dataclasses import dataclass, field
from typing import Protocol


class Listener(Protocol):
    def notify(self, event: str) -> None: ...


@dataclass
class Subject:
    listeners: list[Listener] = field(default_factory=list)

    def register(self, listener: Listener) -> None:
        if all(existing is not listener for existing in self.listeners):
            self.listeners.append(listener)

    def unregister(self, listener: Listener) -> None:
        for index, existing in enumerate(self.listeners):
            if existing is listener:
                del self.listeners[index]
                return
        raise ValueError("listener is not registered")

    def notify_listeners(self, event: str) -> None:
        for listener in tuple(self.listeners):
            listener.notify(event)


@dataclass
class NamedListener:
    name: str

    def notify(self, event: str) -> None:
        print(f"{self.name} received event {event}")


if __name__ == "__main__":
    subject = Subject()
    subject.register(NamedListener("A"))
    subject.register(NamedListener("B"))
    subject.notify_listeners("hello")
