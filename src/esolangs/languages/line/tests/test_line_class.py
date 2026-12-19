"""Brainfuck in Line: docs/proofs/turing-completeness.md.

The picture of a compiled counter machine takes minutes to trace, so the test draws
programs with the same loops.
"""

from __future__ import annotations

import pytest

from esolangs.languages.line.generator.layout import Node
from esolangs.languages.line.generator.render import render
from esolangs.languages.line.interpreter import run
from esolangs.raster import Raster
from tests.interpreters.runner import native_runner


def _draw(code: str) -> Raster:
    """Return the picture of a Brainfuck program.

    The path turns right where a loop ends.  There the cell is 0, so a 1 put in it
    for one more fork turns it back.
    """
    head = last = Node("+")
    side = "next"
    forks: list[Node] = []

    def put(op: str) -> Node:
        nonlocal last, side
        node = Node(op)
        setattr(last, side, node)
        last, side = node, "nonzero" if op == "?" else "next"
        return node

    put("-")
    for char in code:
        if char == "]":
            fork = last.goto = forks.pop()
            last, side = fork, "zero"
            put("+")
            put("?").zero = Node("-")
            put("-")
        elif char == "[":
            forks.append(put("?"))
        else:
            put(char)
    canvas = render(head)
    return Raster(tuple(tuple((v, v, v) for v in row) for row in canvas.pixels))


@pytest.mark.slow
@pytest.mark.parametrize(
    ("code", "shown"),
    [
        # One loop after another, and two inside a third.
        ("++[->+++<]>o[-]+o", "61"),
        ("++[->++[->+>+<<]>>[-<<+>>]<<<]>>o", "6"),
    ],
)
@pytest.mark.slow
def test_brainfuck_loops_can_be_drawn(code: str, shown: str) -> None:
    assert native_runner(run)(_draw(code)) == shown
