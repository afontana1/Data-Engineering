"""Compile a tiny expression tree with a visitor."""

from dataclasses import dataclass
from functools import singledispatchmethod


@dataclass(frozen=True)
class Constant:
    value: int


@dataclass(frozen=True)
class BinaryExpression:
    left: "Node"
    operator: str
    right: "Node"


@dataclass(frozen=True)
class EchoStatement:
    expression: "Node"


type Node = Constant | BinaryExpression | EchoStatement


class CodeGeneratorVisitor:
    @singledispatchmethod
    def visit(self, node: object) -> list[str]:
        raise TypeError(f"Unsupported node: {type(node).__name__}")

    @visit.register
    def _(self, node: Constant) -> list[str]:
        return [f"push {node.value}"]

    @visit.register
    def _(self, node: BinaryExpression) -> list[str]:
        if node.operator not in {"+", "-", "*", "/"}:
            raise ValueError(f"Unsupported operator: {node.operator}")
        return [*self.visit(node.left), *self.visit(node.right), node.operator]

    @visit.register
    def _(self, node: EchoStatement) -> list[str]:
        return [*self.visit(node.expression), "print"]


if __name__ == "__main__":
    tree = EchoStatement(BinaryExpression(Constant(2), "+", Constant(3)))
    print("\n".join(CodeGeneratorVisitor().visit(tree)))
