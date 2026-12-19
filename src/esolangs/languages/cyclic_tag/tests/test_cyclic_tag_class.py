"""Two-counter machines in Cyclic tag: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import tag_system
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the system, which deletes the final counters' units last."""
    rules, word = tag_system.lower(machine[:-REPORTING], start)
    productions, queue, _ = tag_system.cyclic(rules, word)
    return f"{';'.join(productions)},{queue}"


def _run(code: str) -> str:
    """Return the counters, from the deleted bits that stand for a unit left."""
    size = (code.count(";") + 1) // 6
    machine = _Machine(code, ScriptedIO())
    count = steps = 0
    while not machine.halted:
        count += steps % size == 0 and machine.data[0] == "1"
        steps += 1
        machine.step()
    return tag_system.shown(count)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=8, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Cyclic tag", compile_machine)
