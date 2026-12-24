"""Two-counter machines in Forbin: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from typing import Any

import pytest

from esolangs.languages.forbin.interpreter import _step, run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: ``cell flag rest`` is a function that gives the rest for 1 and the flag for 0.
#: A counter is a chain of them, as long as its value, then one whose flag is 0.
#: A stack is one too, with a cell for each bit behind the one that tells it is there.
_CELL = """
cell flag, rest {
    get which {
        for _:which..0 { return flag; }
        return rest;
    }
    return get;
}
apply of, which { return (of which); }
"""


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: one function for each state, called last by another."""
    lines = [_CELL]
    for state, (op, arg, *to) in enumerate(machine):
        names = ["a", "b"]
        if op == "out":
            body = f"out 0,0,1,1,0,0,0,{arg}; s{to[0]} a, b;"
        elif op == "inc":
            names[arg] = f"(cell 1, {names[arg]})"
            body = f"s{to[0]} {', '.join(names)};"
        elif op == "push":
            names[arg] = f"(cell 1, (cell {to[1]}, {names[arg]}))"
            body = f"s{to[0]} {', '.join(names)};"
        elif op == "pop":
            counter = names[arg]
            names[arg] = f"(apply ({counter} 1), 1)"
            some = ", ".join(names)
            body = (
                f"for _:1..({counter} 0) {{"
                f" for _:1..(apply ({counter} 1), 0) {{ s{to[0]} {some}; return 0; }}"
                f" s{to[1]} {some}; return 0; }} s{to[2]} a, b;"
            )
        else:
            counter = names[arg]
            names[arg] = f"({counter} 1)"
            body = (
                f"for _:1..({counter} 0) {{ s{to[0]} {', '.join(names)}; return 0; }}"
                f" s{to[1]} a, b;"
            )
        lines.append(f"s{state} a, b {{ {body} }}")
    lines.append(f"s{len(machine)} a, b {{ }}")
    a, b = ("(cell 1, " * n + "(cell 0, 0)" + ")" * n for n in start)
    lines.append(f"main {{ s0 {a}, {b}; }}")
    return "\n".join(lines)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Forbin", compile_machine, steps=2_000)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def test_a_bit_costs_the_same_on_a_higher_stack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Counts calls: a ``for`` in a function runs its whole body as one step."""
    calls = 0
    enter = _step._enter

    def counted(*args: Any) -> Any:
        nonlocal calls
        calls += 1
        return enter(*args)

    def count(code: str) -> int:
        nonlocal calls
        calls = 0
        _run(code)
        return calls

    monkeypatch.setattr(_step, "_enter", counted)
    first, second = extra_steps(compile_machine, "Forbin", count=count)
    assert second == 2 * first > 0
