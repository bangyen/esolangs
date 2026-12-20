"""Two-counter machines in A Painter Ant: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.a_painter_ant.interpreter import _Machine
from tests.support import displacement
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)
from tests.support.two_stacks import check_stacks, has_stacks

#: The bits are the cells north of the row where the ant walks, which is black at
#: every move.  ``enNws`` ends where it began if the bit is black, else one east.
_WALK = str.maketrans(
    {">": "e", "<": "w", "/": "enNws", "1": "nNPs", "0": "nNps", "!": ""}
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return displacement.lower(machine[:-REPORTING], start).translate(_WALK)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(_decoded, lambda shown: shown, count=8, printing=False)


def _decoded(machine: Machine, start: tuple[int, int]) -> str:
    """Return the counters as the simulator prints them, once a pass changes nothing."""
    ant = _Machine(compile_machine(machine, start))
    before = None
    while (state := (ant.x, ant.y, {k for k, v in ant.grid.items() if v})) != before:
        before = state
        for _ in range(ant.commands_per_pass):
            ant.step()
    ones = {x for x, _ in state[2]}
    if has_stacks(machine):
        return " ".join(displacement.stacks(machine[:-REPORTING], ones))
    first, second = displacement.counters(machine[:-REPORTING], ones)
    return "1" * first + "0" + "1" * second


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("A Painter Ant", compile_machine, steps=100_000)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        _decoded, str, count=8, long=6, final=lambda first, second: f"{first} {second}"
    )
