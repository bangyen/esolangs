"""Cyclic tag systems in im a queue: docs/proofs/turing-completeness.md#im-a-queue."""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.im_a_queue.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.cyclic_words import check_cyclic


def _word(bits: str) -> str:
    """Spell each bit as three, itself in the middle."""
    return "".join(f"0{bit}0" for bit in bits)


def compile_cyclic(productions: Sequence[str], word: str) -> str:
    """Return a program that halts iff the system does.

    Each pass enqueues a block with a 1 in front and removes two.  The first 1
    meets phase 0 and enqueues the word behind one more 0.  That puts all that
    follows one place late, so later blocks are 0s to the system, one per
    production, and the 1 in front meets no word.
    """
    period = 3 * len(productions)
    phases = [""] * period
    phases[0] = "0" + _word(word)
    for index, production in enumerate(productions):
        # The middle of a triple that starts at 3 * index + 1.
        phases[3 * index + 2] = _word(production)
    block = "11" + "10" * (period - 1)
    return block + 2 * "".join(
        "".join("0" + bit for bit in phase) + ";" for phase in phases
    )


def _read(productions: Sequence[str], word: str) -> str:
    """Return the system's bits in the order they are removed, without the blocks'."""
    # A block's bits are told from the word's by following who enqueued them.
    machine = _Machine(compile_cyclic(productions, word), ScriptedIO())
    period = 3 * len(productions)
    owners: list[bool] = []
    read, removed = "", 0
    while not machine.halted:
        op, size = machine.program[machine.position], len(machine.data)
        first = machine.data[0] if size else ""
        machine.step()
        if len(machine.data) > size:
            owners.append(op[0] == "0")
        elif len(machine.data) < size:
            # Triples start one place late, after the first block and one 0.
            if owners[removed] and (removed - period - 1) % 3 == 1:
                read += first
            removed += 1
    return read


def test_cyclic_tag_systems_run() -> None:
    check_cyclic(_read)


def test_blocks_at_most_double_the_work() -> None:
    """A pass removes two blocks and adds one, so half of it is the word's."""
    program = compile_cyclic(["1", "10", "0"], "111")
    machine = _Machine(program, ScriptedIO())
    plain = sum(op[0] == "1" for op in machine.program)
    assert (plain, machine.program.count(";")) == (9, 18)
