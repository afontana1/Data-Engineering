"""An undoable command processor with independent history per instance."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Document:
    text: str = ""


class Command(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...


@dataclass
class AppendText:
    document: Document
    text: str
    _previous: str | None = field(default=None, init=False, repr=False)

    def execute(self) -> None:
        self._previous = self.document.text
        self.document.text += self.text

    def undo(self) -> None:
        if self._previous is None:
            raise RuntimeError("Command has not been executed")
        self.document.text = self._previous


@dataclass
class CommandProcessor:
    history: list[Command] = field(default_factory=list)
    undone: list[Command] = field(default_factory=list)

    def run(self, command: Command) -> None:
        command.execute()
        self.history.append(command)
        self.undone.clear()

    def undo(self) -> bool:
        if not self.history:
            return False
        command = self.history[-1]
        command.undo()
        self.history.pop()
        self.undone.append(command)
        return True

    def redo(self) -> bool:
        if not self.undone:
            return False
        command = self.undone[-1]
        command.execute()
        self.undone.pop()
        self.history.append(command)
        return True


if __name__ == "__main__":
    document = Document()
    processor = CommandProcessor()
    processor.run(AppendText(document, "Hello"))
    processor.run(AppendText(document, " world"))
    print(document.text)
    processor.undo()
    print(document.text)
    processor.redo()
    print(document.text)
