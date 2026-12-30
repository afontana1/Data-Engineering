"""A radio delegates scanning and switching to its current state."""

from collections.abc import Iterator
from itertools import cycle
from typing import Protocol


class RadioState(Protocol):
    name: str

    def scan(self) -> str: ...
    def toggle(self, radio: "Radio") -> None: ...


class BandState:
    def __init__(self, name: str, stations: tuple[str, ...]) -> None:
        self.name = name
        self._stations: Iterator[str] = cycle(stations)

    def scan(self) -> str:
        return f"{next(self._stations)} {self.name}"

    def toggle(self, radio: "Radio") -> None:
        radio.state = radio.fm if self is radio.am else radio.am


class Radio:
    def __init__(self) -> None:
        self.am = BandState("AM", ("1250", "1380", "1510"))
        self.fm = BandState("FM", ("81.3", "89.1", "103.9"))
        self.state: RadioState = self.am

    def scan(self) -> str:
        return self.state.scan()

    def toggle(self) -> None:
        self.state.toggle(self)


if __name__ == "__main__":
    radio = Radio()
    for _ in range(2):
        print(radio.scan())
    radio.toggle()
    for _ in range(2):
        print(radio.scan())
