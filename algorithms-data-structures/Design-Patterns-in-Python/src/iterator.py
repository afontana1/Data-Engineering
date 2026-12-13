"""Built-in iterators and a lazy generator."""

from collections.abc import Iterator


def numbers(stop: int) -> Iterator[int]:
    if stop < 0:
        raise ValueError("stop must be nonnegative")
    yield from range(stop)


if __name__ == "__main__":
    for item in (42, "test", -12.34):
        print(item)
    for item in numbers(5):
        print(item)
