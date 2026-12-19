"""Two-counter machines in INTERCAL: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.intercal.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, where ``.1`` and ``.2`` are 2 if a counter is not 0.

    The count is how many copies are stashed.  ``FORGET`` keeps the jumps few.
    """
    count = len(machine)
    lines: list[str] = []
    for var, value in zip((".1", ".2"), start, strict=True):
        lines.append(f"{var} <- #1")
        lines += [f"STASH {var}", f"{var} <- #2"] * value
    lines.append("(1) NEXT")
    for state, (op, arg, *to) in enumerate(machine):
        lines.append(f"({state + 1})FORGET #1")
        var = f".{arg + 1}"
        if op == "out":
            lines.append(f"READ OUT #{arg + 1}")
        elif op == "inc":
            lines += [f"STASH {var}", f"{var} <- #2"]
        else:
            # ``RESUME #2`` goes to the first branch and ``RESUME #1`` to the next.
            outer, inner = 1000 + 2 * state, 1001 + 2 * state
            lines += [
                f"({outer}) NEXT",
                f"RETRIEVE {var}",
                f"({to[0] + 1}) NEXT",
                f"({outer})({inner}) NEXT",
                "FORGET #1",
                f"({to[1] + 1}) NEXT",
                f"({inner})RESUME {var}",
            ]
            continue
        lines.append(f"({to[0] + 1}) NEXT")
    lines.append(f"({count + 1})GIVE UP")
    # One statement in four must be polite.
    out = []
    for nth, line in enumerate(lines):
        label, rest = "", line
        if line[0] == "(" and not line.endswith(") NEXT"):
            label, rest = line[: line.index(")") + 1], line[line.index(")") + 1 :]
        elif line.count("(") == 2:
            label, rest = line[: line.index(")") + 1], line[line.index(")") + 1 :]
        out.append(f"{label} {'DO' if nth % 4 else 'PLEASE'} {rest}")
    return "\n".join(out)


def _run(code: str) -> str:
    return "".join(str(len(n) - 1) for n in native_runner(run)(code).split())


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("INTERCAL", compile_machine)
