"""Two-counter machines in ``_@/"``: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import re

import pytest

from esolangs.languages.at_slash_quote.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import displacement
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: A bit is three cells, ``^`` then blanks for a 1 and ``^`` in the middle for a 0.
#: Running the first cell moves one on from a 1, and the row below makes it three.
_GROW = "\\~~^~~~~~~\\\\~~~~~~^~~"
#: This makes a 1 and goes to its blank, from either bit, and then back.
_ONE = "\\/\\~~~~^~~~~"
#: Two rows below there is a ``_`` one cell on from the first.
_STOP = "\\~~^^~~~~~~\\~~~~~~^^~~"


def _commands(match: re.Match[str]) -> str:
    run = match[0]
    if run[0] == "<":
        return "~~~~" + "^^^" * len(run) + "~~~~"
    other = {">": "^^^", "/": _GROW, "1": _ONE, "0": _ONE + "/", "!": _STOP}
    return other[run[0]] * len(run)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the tile: the program, the bits, and the two rows with the blanks."""
    code = re.sub(
        r"<+|>+|.", _commands, displacement.lower(machine[:-REPORTING], start)
    )
    # The data pointer walks along the bits from the start to the end of a pass.
    code = f"~~^~~~~~~{code}~~~~~~^~~"
    code = re.sub("~{8}", "", code)
    code += " " * (-len(code) % 3)
    return "\n".join([code, *(row * (len(code) // 3) for row in (" ^ ", " ^^", " _ "))])


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(_decoded, lambda shown: shown, count=8, printing=False)


def _decoded(machine: Machine, start: tuple[int, int]) -> str:
    """Return the counters as the simulator prints them."""
    vm = _Machine(tuple(compile_machine(machine, start).split("\n")), ScriptedIO(""))
    while not vm.halted:
        vm.step()
    ones = {x // 3 for (x, _), cell in vm.cells.items() if x % 3 == 0 and cell == "^"}
    first, second = displacement.counters(machine[:-REPORTING], ones)
    return "1" * first + "0" + "1" * second


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless('_@/"', compile_machine, steps=100_000)
