"""Core observer contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class UpdateObserver(Protocol):
    """Structural contract for subscribers."""

    def update(self, *new_state: Any) -> None:
        """Handle a published state update."""


class Observer(ABC):
    """Base class for concrete observers."""

    _object_counter = 0

    def __init__(self, name: str | None = None):
        self.name = (
            name if name else f"{self.__class__.__name__}{Observer._object_counter}"
        )
        Observer._object_counter += 1

    @abstractmethod
    def update(self, *new_state: Any) -> None:
        """Called by a publisher when state changes."""

    @property
    def object_counter(self) -> int:
        """Return count of instantiated Observer objects."""
        return Observer._object_counter
