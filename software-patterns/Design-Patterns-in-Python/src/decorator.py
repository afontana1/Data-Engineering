"""A timing decorator that preserves the wrapped function's metadata."""

from collections.abc import Callable
from functools import wraps
from time import perf_counter


def time_this[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def decorated(*args: P.args, **kwargs: P.kwargs) -> R:
        start = perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            print(f"{function.__name__} took {perf_counter() - start:.6f} seconds")

    return decorated


@time_this
def count(until: str) -> int:
    """Count up to a number written with optional comma separators."""
    limit = int(until.replace(",", ""))
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    return sum(1 for _ in range(limit))


if __name__ == "__main__":
    for number in ("10,000", "100,000"):
        print(count(number))
