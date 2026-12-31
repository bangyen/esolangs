"""Covers :mod:`esolangs.languages.slow_acv_mammalian.generator`."""

import random

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian.interpreter import _Machine, run
from esolangs.languages.slow_acv_mammalian.wrapping import (
    _balance_mammalian,
    _mammalian,
)
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import parity

#: Whether a LEAPFROG resumes at its target, not after it: programs answer both.
DIALECTS = [True, False]


def _check(source: str, table: str, rows, *, at: bool = False) -> None:
    n = len(table).bit_length() - 1
    for row in rows:
        io = ScriptedIO(f"{row:0{n}b}")
        run(source, io, resume_after=not at)
        assert io.getvalue() == table[row], row
        assert io.reads == n


def _on(used: list[int], n: int, answers: str) -> str:
    """Return the ``n``-input table of ``answers`` read at the inputs ``used``."""
    return "".join(
        answers[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
        for row in range(1 << n)
    )


def _dense(n: int, seed: int = 1847) -> str:
    return f"{random.Random(seed).getrandbits(1 << n):0{1 << n}b}"


@pytest.mark.parametrize("dialect", DIALECTS, ids=str)
def test_every_dialect_answers_every_small_table(dialect) -> None:
    """The doubled sum alone, whichever program ships."""
    for table in ("01", "10", "0010", "0110", "00101101", _dense(5)):
        lookup = input_weights(table, len(table).bit_length() - 1)
        for source in (
            boolean._doubled(lookup),
            boolean.slow_acv_mammalian(table),
        ):
            _check(source, table, range(len(table)), at=dialect)


@pytest.mark.medium
@pytest.mark.parametrize("dialect", DIALECTS, ids=str)
def test_inputs_past_eight_add_whole_moduli(dialect) -> None:
    """The last row's low half fills the modulus: at a sum of 2 it wrapped."""
    for n in (9, 10):
        table = _dense(n)
        source = boolean._doubled(input_weights(table, n))
        rows = [0, 255, 256, 511, (1 << n) - 1, 1 << n - 1, (1 << n - 1) - 1]
        _check(source, table, rows, at=dialect)


@pytest.mark.medium
def test_no_input_pops_more_cells_than_the_zeros_before_it() -> None:
    """The least arity where the pops ran past the zeros into the sum."""
    n = 14
    table = _dense(n)
    source = boolean._doubled(input_weights(table, n))
    rows = random.Random(n).sample(range(1 << n - 1, 1 << n), 8)
    _check(source, table, [0, *rows])


@pytest.mark.medium
@pytest.mark.parametrize("used", [[0, 1, 2], [1, 2, 3, 5], [*range(8)], [*range(10)]])
def test_the_seed_count_finds_what_it_needs_after_the_table(used: list[int]) -> None:
    """At the jump array 2 ends in 48, and a sum past every length holds SPRINT."""
    n = used[-1] + 1
    source = boolean._doubled(input_weights(_on(used, n, _dense(len(used))), n))
    # Every set of the inputs past the eighth, which add a pool or go to another array.
    high = range(1 << max(len(used) - 8, 0))
    for row in {bits << 1 | low for bits in high for low in (0, 1, (1 << n) - 2)}:
        machine = _Machine(source, ScriptedIO(f"{row:0{n}b}"))
        while machine.tokens[machine.ind] != "LEAPFROG":
            machine.step()
        assert machine.lst[2][1:] == (3, 6, 12, 24, 48)
        assert machine.ptr == 0
        assert machine.acc >= len(machine.lst[0])
        while machine.tokens[machine.ind] != "FISSION":
            machine.step()
        cells = machine.lst[0]
        assert cells[(len(cells) - 1) // 2] in (0, 1)


@pytest.mark.medium
def test_ignored_inputs_leave_the_sum_alone() -> None:
    """Leading, inner and trailing ones, among the high inputs and the low."""
    rng = random.Random(1847)
    for used in (
        [0, 1, 2],
        [3, 4, 5],
        [1, 3, 4],
        [2, 4, 7],
        [0, 1, 2, 3, 5, 7, 9, 10],
        [0, 2, 3, 4, 5, 6, 7, 8, 10],
    ):
        n = used[-1] + 1 + used[0] % 2
        table = _on(used, n, _dense(len(used)))
        rows = [0, len(table) - 1, *(rng.randrange(1 << n) for _ in range(12))]
        source = boolean._doubled(input_weights(table, n))
        for dialect in DIALECTS:
            _check(source, table, rows, at=dialect)


def test_mammalian_hands_back_a_program_with_no_words() -> None:
    """The grid wrapper needs at least one token to size a row, so a
    whitespace-only program is returned as it came."""
    assert _mammalian("", 40) == ""
    assert _mammalian("   \n ", 40) == "   \n "


def test_balancing_an_empty_program_returns_it() -> None:
    assert _balance_mammalian("") == ""


@pytest.mark.medium
def test_a_table_past_the_code_retries_with_a_lead_and_a_raise() -> None:
    """Five inputs among twelve: the first layout overlaps the table.

    The loop adds a doubling of lead, then raises the sum a modulus.
    """
    table = _on([1, 3, 6, 8, 10], 12, "01000110100011111100001010110000")
    rows = [0, len(table) - 1, *random.Random(1847).sample(range(1 << 12), 12)]
    source = boolean._doubled(input_weights(table, 12))
    assert source is not None
    for dialect in DIALECTS:
        _check(source, table, rows, at=dialect)


@pytest.mark.medium
def test_symmetric_inputs_add_undoubled() -> None:
    """One program a table, which answers whether LEAPFROG resumes at or after."""
    language = esolangs.Language("SLOW ACV MAMMALIAN")
    for table, size in zip((parity(8), "0" * 255 + "1"), (621, 633), strict=True):
        # The Horner arm's inputs are one undoubled run.
        source = language.generate(table).source
        assert len(source) == size
        rows = [*(1 << count for count in range(8)), 0, 85, 170, 255]
        for dialect in DIALECTS:
            _check(source, table, rows, at=dialect)
