"""Ignored inputs are popped off array 0, or read after the answer is fixed."""

import itertools
import random

import pytest

from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian._mammalian_compact import compact_chain
from esolangs.languages.slow_acv_mammalian._sums import _discard
from esolangs.languages.slow_acv_mammalian.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO


def _check_table(source: str, table: str, **settings: object) -> None:
    n = len(table).bit_length() - 1
    for row, expected in enumerate(table):
        io = ScriptedIO(f"{row:0{n}b}")
        run(source, io, **settings)
        assert io.getvalue() == expected
        assert io.reads == n


def _on(used: list[int], n: int, answers: str) -> str:
    """Return the ``n``-input table of ``answers`` read at the inputs ``used``."""
    return "".join(
        answers[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
        for row in range(1 << n)
    )


def test_a_discard_pops_every_byte_it_read() -> None:
    """Array 0 keeps its cells and gains zeros; the accumulator ends clear."""
    for size, reads in itertools.product((1, 2, 5, 6), (1, 2, 3)):
        code = ["EXCRETE"] * (size - 1) + ["SEED"] * 7 + _discard(size, reads)
        for bits in range(1 << reads):
            machine = _Machine(" ".join(code), ScriptedIO(f"{bits:0{reads}b}"))
            while not machine.halted:
                machine.step()
            assert machine.lst[0] == (7, *[0] * (2 * size - 1)), (size, reads)
            assert (machine.acc, machine.ptr) == (0, 0), (size, reads)


@pytest.mark.parametrize("io_modulus", [255, 256])
def test_ignored_inputs_leave_the_horner_sum_alone(io_modulus: int) -> None:
    """Leading, inner and trailing ignored inputs: every row, all read."""
    for used in ([0, 1, 2], [3, 4, 5], [1, 3, 4], [0, 5], [2, 4]):
        table = _on(used, 6, "10010110"[: 1 << len(used)])
        for resume in ("at", "after"):
            program = boolean._horner(table, 6, io_modulus, resume)
            assert program is not None
            _check_table(program, table, io_modulus=io_modulus, leapfrog_resume=resume)


@pytest.mark.medium
@pytest.mark.parametrize("cell_modulus", [255, 256])
def test_the_chain_discards_ignored_inputs(cell_modulus: int) -> None:
    """Runs before, between and after the read nodes of an asymmetric table."""
    used = [1, 2, 4]
    table = _on(used, 7, "01001101")
    if cell_modulus == 255:
        program = compact_chain(table, 7, modulus=255, essential=used)
    else:
        program = boolean._toggles(table, 7, 256, used, "after")
    _check_table(program, table, cell_modulus=cell_modulus, io_modulus=cell_modulus)


@pytest.mark.medium
def test_eight_essential_inputs_keep_the_horner_arm_at_any_arity() -> None:
    """One ignored input used to cost the chain: 34,330 chars against 3,094."""
    rng = random.Random(1847)
    answers = "".join(rng.choice("01") for _ in range(256))
    alone = len(boolean.slow_acv_mammalian(answers))
    for used in ([*range(8)], [*range(1, 9)], [0, 1, 2, 3, 5, 6, 7, 8]):
        table = _on(used, 9, answers)
        source = boolean.slow_acv_mammalian(table)
        assert len(source) < alone + 150
        for row in rng.sample(range(512), 12):
            io = ScriptedIO(f"{row:09b}")
            run(source, io)
            assert io.getvalue() == table[row]
            assert io.reads == 9


@pytest.mark.medium
@pytest.mark.parametrize("io_modulus", [255, 256])
@pytest.mark.parametrize("resume", ["at", "after"])
def test_scattered_ignored_inputs_put_the_table_first(
    io_modulus: int, resume: str
) -> None:
    """Four gaps push the loop past token 175; a single late one folds and fits."""
    rng = random.Random(1847)
    answers = "".join(rng.choice("01") for _ in range(256))
    for used, first in (([0, 1, 2, 3, 5, 7, 9, 11], True), ([*range(7), 8], False)):
        n = used[-1] + 1
        table = _on(used, n, answers)
        program = boolean._horner(table, n, io_modulus, resume)
        assert program is not None
        assert (program.index("LEAPFROG") < program.index("ACCEPT")) == first
        for row in [0, len(table) - 1, *rng.sample(range(1 << n), 40)]:
            io = ScriptedIO(f"{row:0{n}b}")
            run(program, io, io_modulus=io_modulus, leapfrog_resume=resume)
            assert io.getvalue() == table[row]
            assert io.reads == n
