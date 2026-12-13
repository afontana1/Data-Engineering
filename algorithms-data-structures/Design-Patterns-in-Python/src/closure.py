"""A closure that estimates a derivative with a central difference."""

from collections.abc import Callable


def derivative(function: Callable[[float], float], step: float = 1e-5) -> Callable[[float], float]:
    if step <= 0:
        raise ValueError("step must be positive")

    def estimate(x: float) -> float:
        return (function(x + step) - function(x - step)) / (2 * step)

    return estimate


def quadratic(x: float) -> float:
    return 3 * x**2 + x


if __name__ == "__main__":
    print(quadratic(1.0))
    print(derivative(quadratic)(1.0))
    print(derivative(derivative(quadratic))(1.0))
