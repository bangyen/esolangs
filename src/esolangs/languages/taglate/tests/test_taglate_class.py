"""Two-counter machines in Taglate: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.taglate.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import while_program
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: ``t`` turns a symbol below 10 into the three of ``%0d``, and puts 47 symbols
#: before the queue and 13 after it.  These 13 and the first two of the 47 make five
#: groups of three.  The 0, from the ``//``, marks the end.
_GROWN = "tee" + "f" * 4 + "b" + "f" * 39
#: Each group becomes its sum, which is 133 for a 0 and more for any other.
_SUMS = "gyaegze" + "gyagzf"
#: Take the same from all until the first symbol, which was a 0, is one again.
_EVEN = "gyjgz"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose queue has a 0 and then ``5 n`` symbols for each ``n``.

    These symbols are never 0, and each is one that ``t`` writes as a group.
    """
    machine = machine[:-REPORTING]
    count = while_program.variables(machine)
    past = "gyegz"

    def go(variable: int) -> str:
        return "e" + f"{past}e" * variable

    def back(variable: int) -> str:
        return past + f"e{past}" * (count - 1 - variable)

    def grow(variable: int) -> str:
        # ``t`` adds to the end, so the variable goes there.
        turn = go(variable) + past
        home = f"e{past}" * (count - 1 - variable)
        return turn + _GROWN + _SUMS + _EVEN + home

    words = while_program.Words(
        inc=grow,
        dec=lambda v: go(v) + "fffff" + back(v),
        open=lambda v: go(v) + "gy" + back(v),
        close=lambda v: go(v) + "gz" + back(v),
        write=str,
    )
    code = while_program.lower(machine, start, words)
    return "\0" * count + "\n" + code


def _run(code: str) -> str:
    machine = _Machine(code.splitlines(), ScriptedIO(""))
    while not machine.halted:
        machine.step()
    _, first, second, *_ = "".join("1" if n else "0" for n in machine.queue).split("0")
    return f"{first[::5]}0{second[::5]}"


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=10, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Taglate", compile_machine)
