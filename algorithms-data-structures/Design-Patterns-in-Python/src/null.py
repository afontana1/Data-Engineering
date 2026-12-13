"""A chainable null object for optional collaborators."""

from typing import Any


class Null:
    __slots__ = ()

    def __getattr__(self, name: str) -> "Null":
        return self

    def __call__(self, *args: Any, **kwargs: Any) -> "Null":
        return self

    def __setattr__(self, name: str, value: Any) -> None:
        pass

    def __delattr__(self, name: str) -> None:
        pass

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return "Null()"


NULL = Null()


if __name__ == "__main__":
    print(NULL.missing.method("ignored"))
    print(bool(NULL))
