"""Two-counter machines in Emblema: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.emblema.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: Put the other register's value in ``a``, and leave 0 behind.
_BACK = "* ! { ! + ! } * !"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which holds the counters as ``2^a 3^b``."""
    machine = machine[:-REPORTING]
    lines = [f"go {'+ ' * (2 ** start[0] * 3 ** start[1])}s0"]
    for state, (op, arg, *to) in enumerate(machine):
        here, prime = f"s{state}", 2 + arg
        if op == "inc":
            lines.append(f"{here} {{ ! {'+ ' * prime}! }} {_BACK} s{to[0]}")
            continue
        # ``b`` counts to a multiple, and meets ``a`` on the way if ``a`` is none.
        test = f"+ f{state} " * (prime - 1) + "+"
        divide = "r " * (prime - 1)
        count = f"{{ ! {test} ! }} ! * ! {{ ! + {divide}! }}"
        lines.append(f"{here} {count} {_BACK} s{to[0]}")
        lines.append(f"f{state} * ! s{to[1]}")
    halt = f"s{len(machine)}"
    return "\n".join([*lines, f"{halt} {halt}"])


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    # Counter a's line, the first: "Counter a: 12" or "Counter a: [12]".
    value = int(native_runner(run)(code).split()[2].strip("[]"))
    shown = ["", ""]
    for nth, prime in enumerate((2, 3)):
        while value % prime == 0:
            value //= prime
            shown[nth] += "1"
    return "0".join(shown)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=12, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Emblema", compile_machine)
