"""Separate a shape's geometry from its drawing backend."""

from dataclasses import dataclass
from typing import Protocol


class DrawingAPI(Protocol):
    def draw_circle(self, x: float, y: float, radius: float) -> None: ...


class DrawingAPI1:
    def draw_circle(self, x: float, y: float, radius: float) -> None:
        print(f"API1.circle at {x:.2f}:{y:.2f} radius {radius:.2f}")


class DrawingAPI2:
    def draw_circle(self, x: float, y: float, radius: float) -> None:
        print(f"API2.circle at {x:.2f}:{y:.2f} radius {radius:.2f}")


@dataclass
class Circle:
    x: float
    y: float
    radius: float
    drawing_api: DrawingAPI

    def __post_init__(self) -> None:
        if self.radius < 0:
            raise ValueError("radius must be nonnegative")

    def draw(self) -> None:
        self.drawing_api.draw_circle(self.x, self.y, self.radius)

    def resize(self, factor: float) -> None:
        if factor < 0:
            raise ValueError("factor must be nonnegative")
        self.radius *= factor


if __name__ == "__main__":
    for shape in (Circle(1, 2, 3, DrawingAPI1()), Circle(5, 7, 11, DrawingAPI2())):
        shape.resize(2.5)
        shape.draw()
