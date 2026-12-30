"""Snapshot object state and roll it back on failure."""

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from functools import wraps
from typing import Any


@dataclass
class Memento:
    target: object
    state: dict[str, Any]

    @classmethod
    def capture(cls, target: object) -> "Memento":
        return cls(target, deepcopy(vars(target)))

    def restore(self) -> None:
        vars(self.target).clear()
        vars(self.target).update(deepcopy(self.state))


class Transaction:
    def __init__(self, *targets: object) -> None:
        self.targets = targets
        self.commit()

    def commit(self) -> None:
        self._snapshots = [Memento.capture(target) for target in self.targets]

    def rollback(self) -> None:
        for snapshot in self._snapshots:
            snapshot.restore()


def transactional[**P, R](method: Callable[P, R]) -> Callable[P, R]:
    @wraps(method)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        if not args:
            raise TypeError("transactional methods require an instance")
        snapshot = Memento.capture(args[0])
        try:
            return method(*args, **kwargs)
        except Exception:
            snapshot.restore()
            raise

    return wrapper


@dataclass
class Counter:
    value: int = 0

    @transactional
    def increase(self, amount: int) -> None:
        self.value += amount
        if self.value < 0:
            raise ValueError("counter cannot be negative")


if __name__ == "__main__":
    counter = Counter(1)
    transaction = Transaction(counter)
    counter.increase(2)
    print(counter.value)
    transaction.rollback()
    print(counter.value)
    try:
        counter.increase(-2)
    except ValueError:
        print(counter.value)
