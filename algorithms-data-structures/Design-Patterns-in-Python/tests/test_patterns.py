"""Behavioral checks for the examples and their standalone demonstrations."""

import subprocess
import sys
import unittest
from pathlib import Path

from src.bridge import Circle, DrawingAPI1
from src.command import AppendText, CommandProcessor, Document
from src.factory import PizzaFactory
from src.flyweight import FamilyMember
from src.memento import Counter, Transaction
from src.null import NULL
from src.observer import NamedListener, Subject
from src.prototype import Point
from src.state import Radio
from src.template import FirstToThree
from src.visitor import BinaryExpression, CodeGeneratorVisitor, Constant, EchoStatement

ROOT = Path(__file__).resolve().parents[1]


class PatternTests(unittest.TestCase):
    def test_all_demos_run(self) -> None:
        for path in (ROOT / "src").glob("*.py"):
            if path.name == "__init__.py":
                continue
            with self.subTest(module=path.name):
                result = subprocess.run(
                    [sys.executable, "-B", str(path)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_command_undo_redo_and_new_branch(self) -> None:
        document = Document()
        processor = CommandProcessor()
        processor.run(AppendText(document, "a"))
        processor.run(AppendText(document, "b"))
        self.assertTrue(processor.undo())
        self.assertEqual(document.text, "a")
        self.assertTrue(processor.redo())
        self.assertEqual(document.text, "ab")
        processor.undo()
        processor.run(AppendText(document, "c"))
        self.assertFalse(processor.redo())
        self.assertEqual(document.text, "ac")

    def test_transaction_restores_deep_state(self) -> None:
        point = Point(tags=["original"])
        transaction = Transaction(point)
        point.tags.append("later")
        transaction.rollback()
        self.assertEqual(point.tags, ["original"])
        counter = Counter(1)
        with self.assertRaises(ValueError):
            counter.increase(-2)
        self.assertEqual(counter.value, 1)

    def test_flyweight_shares_only_intrinsic_state(self) -> None:
        first = FamilyMember.create("a", 1, "ATAG")
        second = FamilyMember.create("b", 2, "ATAG")
        self.assertIs(first.genetics, second.genetics)
        self.assertIsNot(first, second)

    def test_observer_uses_listener_identity(self) -> None:
        subject = Subject()
        first = NamedListener("same")
        second = NamedListener("same")
        subject.register(first)
        subject.register(second)
        subject.register(first)
        self.assertEqual(len(subject.listeners), 2)
        subject.unregister(first)
        self.assertIs(subject.listeners[0], second)

    def test_null_discards_chained_operations(self) -> None:
        NULL.missing.method("ignored")
        NULL.anything = 42
        del NULL.anything
        self.assertFalse(NULL)
        self.assertIs(NULL.missing, NULL)

    def test_state_retains_station_positions(self) -> None:
        radio = Radio()
        self.assertEqual(radio.scan(), "1250 AM")
        radio.toggle()
        self.assertEqual(radio.scan(), "81.3 FM")
        radio.toggle()
        self.assertEqual(radio.scan(), "1380 AM")

    def test_prototype_copies_nested_data(self) -> None:
        original = Point(tags=["source"])
        clone = original.clone(x=3)
        clone.tags.append("clone")
        self.assertEqual(original.tags, ["source"])
        self.assertEqual(clone.x, 3)

    def test_visitor_emits_postorder(self) -> None:
        tree = EchoStatement(BinaryExpression(Constant(2), "*", Constant(3)))
        self.assertEqual(CodeGeneratorVisitor().visit(tree), ["push 2", "push 3", "*", "print"])

    def test_invalid_inputs_are_explicit(self) -> None:
        with self.assertRaises(ValueError):
            PizzaFactory.create_pizza("unknown")
        with self.assertRaises(ValueError):
            Circle(0, 0, -1, DrawingAPI1())
        with self.assertRaises(ValueError):
            FirstToThree().play(0)


if __name__ == "__main__":
    unittest.main()
