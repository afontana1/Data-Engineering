"""Clone configured objects without rebuilding them from scratch."""

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Self


class Prototype:
    def clone(self, **changes: object) -> Self:
        duplicate = deepcopy(self)
        for name, value in changes.items():
            if not hasattr(duplicate, name):
                raise AttributeError(name)
            setattr(duplicate, name, value)
        return duplicate


@dataclass
class Point(Prototype):
    x: int = 0
    y: int = 0
    tags: list[str] = field(default_factory=list)

    def move(self, dx: int, dy: int) -> None:
        self.x += dx
        self.y += dy


if __name__ == "__main__":
    original = Point(1, 2, ["original"])
    duplicate = original.clone(x=10)
    duplicate.tags.append("clone")
    print(original)
    print(duplicate)
