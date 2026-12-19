"""Two-counter machines in 6-5: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.six_five.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless

#: Add 1 and take 1 off.
_INC, _DEC = "62", "59"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: cells 0 and 1 are the counters, cell 2 prints."""

    def jump(marker: int) -> str:
        # Operands run from 1 to 9 and on from A.
        return "8" + (str(marker) if marker < 10 else chr(55 + marker))

    # Every state has two markers, the second for a positive counter.
    code = [_INC * start[0], "13", _INC * start[1], "3"]
    for state, (op, arg, *to) in enumerate(machine):
        there, back = ("", "") if arg == 0 else ("13", "3")
        go, *other = [jump(2 * target + 1) for target in to]
        code.append("4")
        if op == "out":
            digit = "6" * 8 + _INC * arg
            code.append(f"1{digit}A{_DEC * arg}{'9' * 8}33{go}4")
        elif op == "inc":
            code.append(f"{there}{_INC}{back}{go}4")
        else:
            positive = jump(2 * state + 2)
            code.append(f"{there}70{positive}{back}{other[0]}")
            code.append(f"4{_DEC}{back}{go}")
    return "".join([*code, "4"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("6-5", compile_machine)
