"""Two-counter machines in Collatz Multiverse: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.collatz_multiverse.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless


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
    """Return the program; counter ``v`` is held as ``2v + 1``, which stays odd."""
    blocks = []
    for state, (op, arg, *_) in enumerate(machine):
        counter = "ab"[arg]
        go = f"go{state}"
        if op == "inc":
            block = [_line(counter, "one", "two"), _line("lineNumber", "z", go)]
        elif op == "out":
            shown = (_line("show1", "z", "c49", show=True), "")[not arg]
            block = [shown or _line("show0", "z", "c48", show=True)]
            block.append(_line("lineNumber", "z", go))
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
        for state, (_, _, *to) in enumerate(machine):
            for index, target in zip(("", "[one]"), to, strict=False):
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
