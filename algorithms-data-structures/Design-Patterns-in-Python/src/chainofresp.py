"""A chain of independent car maintenance handlers."""

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class Car:
    km: int = 11_100
    fuel: int = 5
    oil: int = 5


def handle_fuel(car: Car) -> None:
    if car.fuel < 10:
        car.fuel = 100
        print("Added fuel")


def handle_km(car: Car) -> None:
    if car.km > 10_000:
        car.km = 0
        print("Completed inspection")


def handle_oil(car: Car) -> None:
    if car.oil < 10:
        car.oil = 100
        print("Added oil")


@dataclass
class Garage:
    handlers: list[Callable[[Car], None]] = field(default_factory=list)

    def add_handler(self, handler: Callable[[Car], None]) -> None:
        self.handlers.append(handler)

    def handle_car(self, car: Car) -> None:
        for handler in self.handlers:
            handler(car)


if __name__ == "__main__":
    Garage([handle_fuel, handle_km, handle_oil]).handle_car(Car())
