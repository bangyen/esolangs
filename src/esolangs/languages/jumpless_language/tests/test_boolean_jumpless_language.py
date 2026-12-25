"""Tests for the Jumpless Language Boolean generator."""

import random
import re
from collections.abc import Iterable

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.languages.jumpless_language.generator import (
    _looked_up,
    _string,
    _summed,
    _windowed,
)
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import on_inputs, structured


def _answers(program: str, table: str, rows: Iterable[int] | None = None) -> None:
    n = len(table).bit_length() - 1
    for row in range(len(table)) if rows is None else rows:
        ran = esolangs.run("Jumpless Language", program, stdin=f"{row:0{n}b}").unwrap()
        assert (ran.output, ran.input_reads) == (table[row], n), (table, row)


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_every_table_form_answers(seed: int) -> None:
    """Each form answers alone, on ones and zeros in the majority, inputs ignored."""
    rng = random.Random(seed)
    core = "".join(rng.choice("0001") for _ in range(32))
    shared = "".join(str(int(row.bit_count() > 3)) for row in range(64))
    ends = "".join(bit * 2 for bit in core), core * 2, "1" * 60 + "0" * 4
    for table in (*ends, shared):
        lookup = input_weights(table, 6)
        programs = [_looked_up(lookup), _summed(lookup)]
        if table != shared:
            programs = programs[:1]
        for program in programs:
            assert program is not None
            _answers(program, table)


@pytest.mark.medium
def test_the_loop_writes_every_block() -> None:
    """Each block of 16 is in the string, and rows of both halves of lines answer.

    A run writes up to 131,088 digits and hops down as often, 2 s, so few rows run.
    """
    string = _string()
    assert len({string[at : at + 16] for at in range(len(string) - 15)}) == 1 << 16
    rng = random.Random(1)
    core = "".join(rng.choice("01") for _ in range(64))
    program = _windowed(input_weights(core * 2, 7))
    assert program is not None
    _answers(program, core * 2, (0, 18, 101))


def _landed_on(program: str) -> tuple[int, list[int]]:
    """Return the loop's line and the cells in use that a hop lands on.

    Read off the program: a table line moves up, and each hop takes one stride off
    until the pointer is in the string, 17 cells or more below 0.
    """
    lines = program.split("\n")
    start = lines.index("Move -1") + 1
    (stride,) = (
        int(hop) for hop in re.findall(r"^Move -(\d{3,})$", program, re.MULTILINE)
    )
    (past,) = (
        int(cell) for cell in re.findall(r"^Set -(\d+) \*3$", program, re.MULTILINE)
    )
    named = re.findall(
        r"^(?:Set|Toggle|Input|Output) \|*\*?(\d+)", program, re.MULTILINE
    )
    used = {int(cell) for cell in named}
    assert {0, 1, 2, 3, 4, 5, *range(48, 53), start} <= used
    landed = []
    moves = [int(line[5:]) for line in lines[lines.index("Halt") + 1 :]]
    assert moves
    for move in moves:
        # The loop leaves the pointer 17 cells above the string's last digit.
        hops, last = divmod(move + 17, stride)
        assert hops
        last += 1 - past
        assert 1 - past <= last <= -17
        landed += [c for c in used if (c - last) % stride == 0 and c < last + move]
    return start, landed


@pytest.mark.medium
def test_no_hop_lands_on_a_cell_in_use() -> None:
    """A hop on cells 48 to 52 left the loop early, and the row never halted."""
    rng, starts = random.Random(1), set()
    for n in range(6, 12):
        for ignored in range(n - 5):
            size = 1 << (n - ignored)
            core = "".join(rng.choice("01") for _ in range(size))
            program = _windowed(input_weights(core * (1 << ignored), n))
            assert program is not None
            start, landed = _landed_on(program)
            assert not landed, (n, ignored, start)
            starts.add(start)
    assert len([start for start in starts if start < 48]) > 9
    # Rows that never halted; the last table's loop starts at line 47.
    core = format(random.Random(1).getrandbits(1 << 10), "01024b")
    last = on_inputs(core, (0, *range(2, 11)), 11)
    for table, row in (
        (structured(10)[33], 448),
        (structured(10)[16], 320),
        (last, 1152),
    ):
        program = esolangs.generate("Jumpless Language", table).source
        assert isinstance(program, str)
        assert not _landed_on(program)[1]
        _answers(program, table, [row])
