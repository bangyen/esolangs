"""Machines with two stacks at a constant cost a step: docs/proofs/efficiency.md."""

from __future__ import annotations

import importlib

import pytest

from esolangs import ExecutionLimits, Language
from tests.support import subtract_machine
from tests.support.counter_machine import REPORTING, Machine

#: The language, its class test, and whether its compiler drops the last states.
_COMPILERS = [
    ("///", "slashes", True),
    ("1 + i", "one_i", False),
    ("Algebraic Programming Language", "algebraic_programming_language", True),
    ("Bitdeque", "bitdeque", True),
    ("Bleh", "bleh", False),
    ("Chicken", "chicken", False),
    ("Collatz Multiverse", "collatz_multiverse", False),
    ("Eval", "eval", False),
    ("FALSE", "false", False),
    ("Fargo", "fargo", False),
    ("Fish", "fish", False),
    ("Inject", "inject", True),
    ("INTERCAL", "intercal", False),
    ("Jumpless Language", "jumpless_language", True),
    ("Piet", "piet", True),
    ("Pilas", "pilas", False),
    ("Q-BAL", "q_bal", False),
    ("Quassaunt", "quassaunt", False),
    ("S*bleq", "s_bleq", False),
    ("Shakespeare", "shakespeare", False),
    ("Smu", "smu", False),
    ("Sonata", "sonata", True),
    ("StackFlow", "stackflow", False),
    ("Stisp", "stisp", True),
    ("Subleq", "subleq", False),
    ("Thue", "thue", False),
    ("Trml", "trml", True),
    ("Underload", "underload", False),
    ("Whitespace", "whitespace", False),
]
_HEIGHTS = (2, 4, 8)


def _moving(height: int, moves: int) -> Machine:
    """Return a machine that moves ``height`` bits to the other stack 1 or 3 times.

    Only where two states go next depends on these, so all have the same size.
    """
    tallest = _HEIGHTS[-1]
    halt = 9 + tallest
    machine: Machine = [("push", 0, 10, 0)]
    for move in range(3):
        at, stack = 1 + 3 * move, move % 2
        machine += [
            ("pop", stack, at + 1, at + 2, halt if move + 1 == moves else at + 3),
            ("push", 1 - stack, at, 1),
            ("push", 1 - stack, at, 0),
        ]
    for nth in range(1, tallest):
        machine.append(("push", 0, 10 + nth if nth + 1 < height else 1, nth % 2))
    return machine


def _subtract(machine: Machine, _start: tuple[int, int]) -> str:
    """S*bleq's compiler, which its class test spells in the call."""
    return subtract_machine.lower(
        machine,
        lambda take, off, to: (off, take, to),
        lambda cell: (-3, cell),
        held=True,
    )


def _more(name: str, package: str, *, drops: bool) -> tuple[int, int]:
    """Return how much more two moves take with 2 bits more, and with 4 more again."""
    path = f"esolangs.languages.{package}.tests.test_{package}_class"
    module = importlib.import_module(path)
    compiler = getattr(module, "compile_stacks", module.compile_machine)
    if package == "s_bleq":
        compiler = _subtract
    reports: Machine = [("out", 0, 0)] * REPORTING if drops else []

    def steps(height: int, moves: int) -> int:
        code = compiler([*_moving(height, moves), *reports], (0, 0))
        result = Language(name).run(code, limits=ExecutionLimits(max_steps=10**6))
        assert result.error is None
        assert result.observation.steps is not None
        return result.observation.steps

    low, middle, high = (steps(height, 3) - steps(height, 1) for height in _HEIGHTS)
    return middle - low, high - middle


@pytest.mark.medium
@pytest.mark.parametrize(("name", "package", "drops"), _COMPILERS)
def test_a_bit_costs_the_same_on_a_higher_stack(
    name: str, package: str, *, drops: bool
) -> None:
    first, second = _more(name, package, drops=drops)
    assert second == 2 * first


def test_brainfuck_is_dearer_on_a_higher_stack() -> None:
    """Control: its compiler walks along the stack."""
    first, second = _more("brainfuck", "brainfuck", drops=False)
    assert second > 2.2 * first
