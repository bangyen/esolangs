"""Two-counter machines in Collatz Multiverse: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.collatz_multiverse.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks, extra_steps, has_stacks


def _line(target: str, times: str, plus: str, *, show: bool = False) -> str:
    return f"{target} = {times} x + {plus}, {'DO' if show else 'NOT'} PRINT."


def _constant(name: str, value: int) -> list[str]:
    """Set an unused variable: an odd value doubles from an odd one, give or take 1."""
    if value == 0:
        return []
    if value % 2 == 0:
        return [*_constant(name, value - 1), _line(name, "one", "one")]
    steps = []
    while value > 1:
        half = value // 2
        steps.append("one" if half % 2 else "negativeOne")
        value = half if half % 2 else half + 1
    return [
        _line(name, "z", "one"),
        *(_line(name, "two", step) for step in reversed(steps)),
    ]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program; counter ``v`` is held as ``2v + 1``, which stays odd.

    A stack is an array, with a 1 for a 1, a 3 for a 0 and nothing at the bottom.
    ``a`` and ``b`` are then the places of the tops.
    """
    blocks = []
    for state, (op, arg, *to) in enumerate(machine):
        counter = "ab"[arg]
        go = f"go{state}"
        if op == "inc":
            block = [_line(counter, "one", "two"), _line("lineNumber", "z", go)]
        elif op == "out":
            shown = (_line("show1", "z", "c49", show=True), "")[not arg]
            block = [shown or _line("show0", "z", "c48", show=True)]
            # 48 is halved until it is odd, so that the next 0 can be set.
            block += [_line("show0", "z", "z")] * (4 * (arg == 0))
            block.append(_line("lineNumber", "z", go))
        elif op == "push":
            bit = "one" if to[1] else "three"
            block = [_line(counter, "one", "two")]
            block.append(_line(f"stack{counter}[{counter}]", "z", bit))
            block.append(_line("lineNumber", "z", go))
        elif op == "pop":
            block = [
                _line("none", "z", f"stack{counter}[{counter}]"),
                _line(counter, "one", "drop[none]"),
                _line("lineNumber", "z", f"{go}[none]"),
            ]
        else:
            block = [
                _line("none", "z", f"isOne[{counter}]"),
                _line(counter, "one", "step[none]"),
                _line("lineNumber", "z", f"{go}[none]"),
            ]
        blocks.append(block)

    def build(header: int) -> tuple[list[str], list[str]]:
        """Return the constants and the blocks, the first at line ``header + 1``."""
        body: list[str] = []
        begins = []
        for block in blocks:
            if (header + len(body) + len(block)) % 2 == 0:
                body.append(_line("pad", "z", "z"))  # a jump works on odd lines
            begins.append(header + len(body) + 1)
            body += block
        begins.append(header + len(body) + 1)
        head = [
            _line("one", "z", "negativeOne"),
            _line("one", "negativeOne", "z"),
            *_constant("two", 2),
            _line("step", "z", "negativeOne"),
            _line("step", "one", "negativeOne"),
            _line("isOne[one]", "z", "one"),
            *_constant("a", 2 * start[0] + 1),
            *_constant("b", 2 * start[1] + 1),
            *_constant("c48", 48),
            *_constant("c49", 49),
        ]
        if has_stacks(machine):
            head += _constant("three", 3)
            for bit in ("one", "three"):
                head.append(_line(f"drop[{bit}]", "z", "negativeOne"))
                head.append(_line(f"drop[{bit}]", "one", "negativeOne"))
        for state, (op, _, *to) in enumerate(machine):
            places, targets = ("", "[one]"), to
            if op == "push":
                targets = to[:1]
            elif op == "pop":
                places, targets = ("[one]", "[three]", ""), to
            for index, target in zip(places, targets, strict=False):
                # The pointer moves on from the line it is given.
                head += _constant(f"go{state}{index}", begins[target] - 1)
        return head, body

    size = 0
    while len(build(size)[0]) > size:
        size += 1
    head, body = build(size)
    return "\n".join([*head, *[_line("pad", "z", "z")] * (size - len(head)), *body])


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Collatz Multiverse", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, native_runner(run), count=20)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Collatz Multiverse")
    assert second == 2 * first
