"""Knowledge sources cooperate through a shared blackboard."""

import random
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Blackboard:
    problems: int = 0
    suggestions: int = 0
    progress: int = 0
    contributions: list[str] = field(default_factory=list)
    experts: list["Expert"] = field(default_factory=list)

    def add_expert(self, expert: "Expert") -> None:
        self.experts.append(expert)

    def record(self, name: str, problems: int, suggestions: int, progress: int) -> None:
        self.problems += problems
        self.suggestions += suggestions
        self.progress = min(100, self.progress + progress)
        self.contributions.append(name)


class Expert(Protocol):
    def is_eager_to_contribute(self) -> bool: ...
    def contribute(self) -> None: ...


class Student:
    def __init__(self, board: Blackboard, rng: random.Random) -> None:
        self.board, self.rng = board, rng

    def is_eager_to_contribute(self) -> bool:
        return True

    def contribute(self) -> None:
        self.board.record(
            "Student", self.rng.randint(1, 10), self.rng.randint(1, 10), self.rng.randint(1, 2)
        )


class Scientist:
    def __init__(self, board: Blackboard, rng: random.Random) -> None:
        self.board, self.rng = board, rng

    def is_eager_to_contribute(self) -> bool:
        return self.rng.choice((True, False))

    def contribute(self) -> None:
        self.board.record(
            "Scientist",
            self.rng.randint(10, 20),
            self.rng.randint(10, 20),
            self.rng.randint(10, 30),
        )


class Professor:
    def __init__(self, board: Blackboard, rng: random.Random) -> None:
        self.board, self.rng = board, rng

    def is_eager_to_contribute(self) -> bool:
        return self.board.problems > 100

    def contribute(self) -> None:
        self.board.record(
            "Professor", self.rng.randint(1, 2), self.rng.randint(10, 20), self.rng.randint(10, 100)
        )


class Controller:
    def __init__(self, board: Blackboard) -> None:
        self.board = board

    def run(self, max_rounds: int = 1_000) -> list[str]:
        for _ in range(max_rounds):
            if self.board.progress >= 100:
                return self.board.contributions
            for expert in self.board.experts:
                if self.board.progress >= 100:
                    break
                if expert.is_eager_to_contribute():
                    expert.contribute()
        raise RuntimeError("Blackboard made insufficient progress")


if __name__ == "__main__":
    board = Blackboard()
    rng = random.Random(42)
    for expert_type in (Student, Scientist, Professor):
        board.add_expert(expert_type(board, rng))
    print(Controller(board).run())
