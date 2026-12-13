"""Treat leaves and groups through the same component interface."""

from dataclasses import dataclass, field
from typing import Protocol


class Component(Protocol):
    def perform(self) -> None: ...


@dataclass(frozen=True)
class Leaf:
    name: str

    def perform(self) -> None:
        print(self.name)


@dataclass
class Composite:
    children: list[Component] = field(default_factory=list)

    def add(self, child: Component) -> None:
        self.children.append(child)

    def remove(self, child: Component) -> None:
        self.children.remove(child)

    def perform(self) -> None:
        for child in self.children:
            child.perform()


if __name__ == "__main__":
    Composite([Leaf("first"), Composite([Leaf("nested")])]).perform()
