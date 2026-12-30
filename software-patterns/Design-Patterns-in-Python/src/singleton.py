"""A singleton and a Borg object with shared state."""

from typing import ClassVar, Self


class Singleton:
    _instance: ClassVar["Singleton | None"] = None

    def __new__(cls) -> Self:
        if cls._instance is None or not isinstance(cls._instance, cls):
            cls._instance = super().__new__(cls)
        return cls._instance


class Borg:
    _shared_state: ClassVar[dict[str, object]] = {}

    def __init__(self) -> None:
        self.__dict__ = self._shared_state


if __name__ == "__main__":
    first = Singleton()
    first.value = 12
    second = Singleton()
    print(first is second, second.value)

    first_borg = Borg()
    first_borg.value = 12
    second_borg = Borg()
    print(first_borg is second_borg, second_borg.value)
