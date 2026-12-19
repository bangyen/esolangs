"""Two-counter machines in Bitwise Cyclic Tag: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import re

from esolangs.languages.bitwise_cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import tag_system
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program for a cyclic tag system: ``1x`` for each bit, then ``0``."""
    rules, word = tag_system.lower(machine[:-REPORTING], start)
    productions, queue, _ = tag_system.cyclic(rules, word)
    program = "".join(
        "".join("1" + bit for bit in production) + "0" for production in productions
    )
    return f"{program},{queue}"


def _run(code: str) -> str:
    """Return the counters, from the deleted bits that stand for a unit left."""
    machine = _Machine(code, ScriptedIO())
    # One ``0`` to a production, and six productions to a symbol.
    program = re.sub("1.", "", code.partition(",")[0])
    size = len(program) // 6
    count = 0
    while not machine.halted:
        steps, bit = machine.read, machine.data[0]
        machine.step()
        count += machine.read != steps and steps % size == 0 and bit == "1"
    return tag_system.shown(count)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=4, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bitwise Cyclic Tag", compile_machine)
