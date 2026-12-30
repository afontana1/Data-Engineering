"""Swap algorithms at runtime through a callable strategy."""

from collections.abc import Callable
from dataclasses import dataclass

Strategy = Callable[[str], str]


def uppercase(value: str) -> str:
    return value.upper()


def titlecase(value: str) -> str:
    return value.title()


@dataclass
class Formatter:
    strategy: Strategy = str.casefold

    def format(self, value: str) -> str:
        return self.strategy(value)


if __name__ == "__main__":
    formatter = Formatter()
    print(formatter.format("Hello WORLD"))
    formatter.strategy = uppercase
    print(formatter.format("Hello WORLD"))
    formatter.strategy = titlecase
    print(formatter.format("Hello WORLD"))
