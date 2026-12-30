"""A wrapper that limits access to selected attributes."""

from typing import Any


class RestrictingWrapper:
    def __init__(self, wrapped: object, blocked: set[str] | frozenset[str]) -> None:
        self._wrapped = wrapped
        self._blocked = frozenset(blocked)

    def __getattr__(self, name: str) -> Any:
        if name in self._blocked:
            raise AttributeError(name)
        return getattr(self._wrapped, name)


if __name__ == "__main__":
    from types import SimpleNamespace

    wrapped = RestrictingWrapper(SimpleNamespace(public="hello", secret="hidden"), {"secret"})
    print(wrapped.public)
