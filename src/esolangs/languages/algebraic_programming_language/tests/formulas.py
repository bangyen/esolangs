"""Bounds for inline expressions and shared, ordered expression frames."""

from itertools import product
from typing import cast

from esolangs.languages.algebraic_programming_language._lookup import lookup_commands
from esolangs.languages.algebraic_programming_language.interpreter import (
    _advance,
    _Machine,
)
from esolangs.languages.algebraic_programming_language.interpreter._parse import (
    _Definition,
    _Node,
)
from esolangs.runtime.io import IO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: a lookup's closed form, or the expression's dearest assignment."""
    if packed := lookup_commands(n, program):
        return {"E": packed}
    machine = _Machine(program, IO())
    state = machine.state
    for _ in machine.lines:
        state, _output = _advance(state, machine.lines, (0,) * n)
    root = state.frames[-1].work[0][0]
    worst = 0
    for bits in product((0, 1), repeat=n):
        inputs = dict(zip(state.globals, bits, strict=True))
        worst = max(worst, _Costs(inputs, dict(state.defs)).steps(root))
    # One step a line, and the printing return.
    return {"E": len(machine.lines) + worst + 1}


class _Costs:
    """Each node's value and steps under one assignment, every body once."""

    def __init__(self, inputs: dict[str, int], defs: dict[str, _Definition]) -> None:
        self.inputs = inputs
        self.defs = defs
        self.calls: dict[tuple[str, tuple[int, ...]], tuple[int, int]] = {}

    def steps(self, node: _Node) -> int:
        return self.node(node, self.inputs)[1]

    def node(self, node: _Node, names: dict[str, int]) -> tuple[int, int, bool]:
        """Value, steps, and whether a ``$`` left the body."""
        if node[0] == "lit":
            return cast("int", node[1]), 1, False
        if node[0] == "var":
            return names[node[1]], 1, False
        if node[0] == "ret":
            value, steps, _ = self.node(node[1], names)
            return value, steps + 2, True
        if node[0] == "bin":
            op, steps = node[1], 1
            left, spent, left_body = self.node(node[2], names)
            steps += spent
            if left_body:
                return left, steps, True
            if op in "&|" and (left != 0) == (op == "|"):
                return left, steps + 1, False
            right, spent, left_body = self.node(node[3], names)
            steps += spent + 1
            if left_body:
                return right, steps, True
            value = right if op in "&|" else _arithmetic(op, left, right)
            return value, steps + 1, False
        assert node[0] == "call", node
        steps, values = 1, []
        for argument in node[2]:
            value, spent, _ = self.node(argument, names)
            values.append(value)
            steps += spent + 1
        value, spent = self.call(node[1], tuple(values))
        return value, steps + spent, False

    def call(self, name: str, values: tuple[int, ...]) -> tuple[int, int]:
        """The body's value and steps, one to close each statement."""
        key = name, values
        if key not in self.calls:
            definition = self.defs[name]
            names = {**self.inputs, **dict(zip(definition.params, values, strict=True))}
            total = value = 0
            for body in definition.body:
                value, steps, done = self.node(body, names)
                total += steps + 1
                if done:
                    break
            self.calls[key] = value, total
        return self.calls[key]


def _arithmetic(op: str, left: int, right: int) -> int:
    return {"+": left + right, "-": left - right, "*": left * right}.get(
        op, left % right if op == "%" and right else 0
    )
