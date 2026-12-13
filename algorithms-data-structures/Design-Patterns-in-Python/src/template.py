"""A template method fixes the game loop while subclasses supply the rules."""

from abc import ABC, abstractmethod


class Game(ABC):
    def play(self, players: int) -> int:
        if players < 1:
            raise ValueError("players must be positive")
        self.initialize(players)
        turn = 0
        while not self.is_finished():
            self.make_play(turn % players)
            turn += 1
        return self.winner()

    @abstractmethod
    def initialize(self, players: int) -> None: ...

    @abstractmethod
    def make_play(self, player: int) -> None: ...

    @abstractmethod
    def is_finished(self) -> bool: ...

    @abstractmethod
    def winner(self) -> int: ...


class FirstToThree(Game):
    def initialize(self, players: int) -> None:
        self.scores = [0] * players

    def make_play(self, player: int) -> None:
        self.scores[player] += 1

    def is_finished(self) -> bool:
        return max(self.scores) >= 3

    def winner(self) -> int:
        return self.scores.index(max(self.scores))


if __name__ == "__main__":
    print(f"Winner: player {FirstToThree().play(2)}")
