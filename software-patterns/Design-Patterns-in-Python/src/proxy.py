"""A proxy that changes division by zero into a defined result."""

from dataclasses import dataclass, field
from typing import Protocol


class Arithmetic(Protocol):
    def add(self, x: float, y: float) -> float: ...
    def subtract(self, x: float, y: float) -> float: ...
    def multiply(self, x: float, y: float) -> float: ...
    def divide(self, x: float, y: float) -> float: ...


class Math:
    def add(self, x: float, y: float) -> float:
        return x + y

    def subtract(self, x: float, y: float) -> float:
        return x - y

    def multiply(self, x: float, y: float) -> float:
        return x * y

    def divide(self, x: float, y: float) -> float:
        return x / y


@dataclass
class SafeMathProxy:
    math: Arithmetic = field(default_factory=Math)

    def add(self, x: float, y: float) -> float:
        return self.math.add(x, y)

    def subtract(self, x: float, y: float) -> float:
        return self.math.subtract(x, y)

    def multiply(self, x: float, y: float) -> float:
        return self.math.multiply(x, y)

    def divide(self, x: float, y: float) -> float:
        return float("inf") if y == 0 else self.math.divide(x, y)


if __name__ == "__main__":
    proxy = SafeMathProxy()
    for operation in (proxy.add, proxy.subtract, proxy.multiply, proxy.divide):
        print(operation(4, 2))
    print(proxy.divide(4, 0))
