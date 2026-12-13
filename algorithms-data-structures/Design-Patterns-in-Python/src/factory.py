"""A factory method with explicit handling for unknown pizza types."""

from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar


@dataclass(frozen=True)
class Pizza:
    name: str
    price: Decimal


class PizzaFactory:
    _menu: ClassVar[dict[str, Decimal]] = {
        "HamMushroom": Decimal("8.50"),
        "Deluxe": Decimal("10.50"),
        "Hawaiian": Decimal("11.50"),
    }

    @classmethod
    def create_pizza(cls, pizza_type: str) -> Pizza:
        try:
            return Pizza(pizza_type, cls._menu[pizza_type])
        except KeyError as exc:
            raise ValueError(f"Unknown pizza type: {pizza_type}") from exc


if __name__ == "__main__":
    for pizza_type in PizzaFactory._menu:
        pizza = PizzaFactory.create_pizza(pizza_type)
        print(f"Price of {pizza.name} is {pizza.price}")
