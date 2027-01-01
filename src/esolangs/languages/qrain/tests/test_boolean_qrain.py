"""Tests for the Qrain Boolean generator."""

from collections.abc import Iterable, Iterator
from random import Random

import pytest

import esolangs
from esolangs.generation.projection import input_weights, readings
from esolangs.languages.qrain import lookup
from esolangs.languages.qrain.generator import _quads
from esolangs.languages.qrain.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    constant_programs,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            assert_analysis_complement("Qrain", "input_weights")
        assert_every_row("Qrain", table)


def _check_constants() -> None:
    for n, bit, _options, program in constant_programs("Qrain", range(1, 13)):
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Qrain", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "Q", expected=n)
            machine = _Machine("".join(program.split()), io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, n + 10 - 2 * int(bit), written=written)
            assert steps == n + 10 - 2 * int(bit)
            assert io.getvalue() == bit
            length = n + 10 - 2 * int(bit)
            control = max((length - 4).bit_length() + 2, length.bit_length() + 1)
            assert (
                written.bits
                == control + 8 * n + 7 - int(bit) - (n == 1) + n.bit_length()
            )
            assert io.input_char() == ord("Q")
    assert (
        sum(len(esolangs.generate("Qrain", f"{v:08b}").source) for v in range(256))
        == 19210
    )


def _queue_after(code: str) -> tuple[int, ...]:
    """Run ``code`` on one cell and return its queue; ``-`` on empty raises."""
    machine = _Machine(code, ScriptedIO(""))
    while not machine.halted:
        machine.step()
    return tuple(machine.queues.get(0, ()))


@pytest.mark.parametrize("setup", [lookup.HUNDRED, lookup.TEN])
def test_each_four_row_pattern_reads_from_its_commands(setup: lookup.Setup) -> None:
    """From the start queue, each book path's queue, turned per row, fronts it."""
    assert sorted(setup.book) == [f"{v:04b}" for v in range(16)]
    if setup.loop is not None:
        assert _queue_after(setup.start) == _queue_after("+" + setup.loop)
    for pattern, ops in setup.book.items():
        start = setup.start + ops
        assert "".join(map(str, _queue_after(start))) == setup.queue(ops)
        for row, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
            turn = setup.first + setup.a_turns * a + setup.b_turns * b
            turned = _queue_after(start + "+-" * turn)
            assert 1 - (turned[:1] or (0,))[0] == int(pattern[row]), (pattern, row)
        # A dead cell, as written or after a halving's ``[-]``, clears.
        for code in (start, start + "[-]", setup.start, ""):
            assert _queue_after(code + setup.clear) == ()


def _forced_rows(program: str, table: str, rows: Iterable[int]) -> None:
    """Every row answers, reading each input once and EOF at most once."""
    n = len(table).bit_length() - 1
    for row in rows:
        io = ScriptedIO(f"{row:0{n}b}")
        run(program, io)
        assert io.getvalue() == table[row], (table, row)
        assert io.reads == n, (table, row)
        assert io.past_end <= 1, (table, row)


def _quad_programs(table: str) -> Iterator[str]:
    n = len(table).bit_length() - 1
    for kept in readings(table, n):
        _, projected = input_weights(table, n, essential=kept)
        for setup in (lookup.HUNDRED, lookup.TEN):
            yield from filter(None, _quads(projected, kept, n, setup))


def _tables(n: int, seed: int) -> list[str]:
    draw = Random(seed)
    dense = [f"{draw.getrandbits(1 << n):0{1 << n}b}" for _ in range(2)]
    sparse = "".join("1" if draw.randrange(16) == 0 else "0" for _ in range(1 << n))
    return [t for t in (*dense, sparse) if "0" in t and "1" in t]


@pytest.mark.slow
def test_four_row_words_answer_every_row() -> None:
    """Every word of four rows a cell, forced, on every row at n<=8, sampled above."""
    # Every table reaches the route (2 to 16 programs on 2027-01-01): a route
    # that stopped building would otherwise check nothing.
    for n in range(2, 9):
        for table in _tables(n, n):
            programs = list(_quad_programs(table))
            assert len(programs) >= 2, (n, table)
            for program in programs:
                _forced_rows(program, table, range(1 << n))
    draw = Random(10)
    for n in (10, 12):
        for table in _tables(n, n):
            programs = list(_quad_programs(table))
            assert len(programs) >= 2, (n, table)
            for program in programs:
                _forced_rows(program, table, draw.sample(range(1 << n), 4))
