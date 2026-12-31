"""Execution tests for the B-tapemark boolean generator."""

import random
from itertools import product

import pytest

import esolangs
from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.projection import input_weights
from esolangs.languages.b_tapemark import generator as tools
from esolangs.languages.b_tapemark import lockstep
from esolangs.languages.b_tapemark.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import assert_constant_roots
from tests.support.witness_tables import witnesses

READINGS = ("new", "old")


def execute(program: str, bits: str, swap_marker: str = "new") -> tuple[str, int]:
    """Run ``program`` with one input line per bit."""
    io = ScriptedIO(bits)
    run(program, io, swap_marker=swap_marker)
    return io.getvalue(), io.reads


def _answers(program: str, table: str, rows, swap_marker: str) -> bool:
    n = len(table).bit_length() - 1
    return all(
        execute(program, f"{row:0{n}b}", swap_marker) == (table[row], n) for row in rows
    )


def test_both_readings_answer_every_program() -> None:
    """One program, generated under either setting, answers under both readings."""
    assert_analysis_complement("B-tapemark", "input_weights", "00001010")
    tables = [table for n in (1, 2, 3) for table in witnesses(n)]
    tables += ["01101001", "0110100110010110"]
    language = esolangs.Language("B-tapemark")
    for table in tables:
        programs = {
            str(
                language.generate(
                    table, settings=language.settings(swap_marker=marker)
                ).source
            )
            for marker in READINGS
        }
        (program,) = programs
        for marker in READINGS:
            assert _answers(program, table, range(len(table)), marker)


def test_the_detour_is_what_the_old_reading_needs(monkeypatch) -> None:
    """Without the ``|`` that takes back its step, the old reading misses rows."""
    table = "0110100110010110"
    program = tools.b_tapemark(table)
    assert _answers(program, table, range(16), "old")
    detour = {at: char for at, char in lockstep._FIXER.items() if char != "|"}
    monkeypatch.setattr(lockstep, "_FIXER", detour)
    broken = tools.b_tapemark(table)
    assert _answers(broken, table, range(16), "new")
    assert not _answers(broken, table, range(16), "old")


def test_swap_marker_must_be_a_registered_value() -> None:
    with pytest.raises(esolangs.ArgumentError):
        esolangs.Language("B-tapemark").settings(swap_marker="sideways")


@pytest.mark.medium
@pytest.mark.parametrize(
    "ones", [(0, 15, 31), pytest.param(range(32), marks=pytest.mark.slow)]
)
def test_every_one_hot_table_is_addressed(ones: tuple[int, ...] | range) -> None:
    """One row answering ``1`` pins the arrival on that row alone."""
    for one in ones:
        table = "".join("1" if i == one else "0" for i in range(32))
        program = tools.b_tapemark(table)
        for bits in map("".join, product("01", repeat=5)):
            for marker in READINGS:
                assert execute(program, bits, marker) == (table[int(bits, 2)], 5)


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_each_input_and_prints_a_literal(n, bit) -> None:
    if n == 1 and bit == "0":
        assert_constant_roots("B-tapemark", run)
    table = bit * (1 << n)
    default = tools.b_tapemark(table)
    assert default == ">" + "-|" * (n - 1) + "-" + bit + "!"
    for options in ({}, {"width": 1}, {"width": 8}, {"width": 40}, {"balance": True}):
        program = esolangs.generate("B-tapemark", table, **options).source
        for row in range(1 << n):
            for marker in READINGS:
                assert execute(program, f"{row:0{n}b}", marker) == (bit, n)


@pytest.mark.medium
def test_width_is_kept_from_five_columns() -> None:
    """A fold turns around a three-cell op, and the table fits any width from 5."""
    for n in range(1, 7):
        table = f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}"
        natural = tools.b_tapemark(table)
        assert grid_area(tools.b_tapemark(table, grid_width(natural))) <= grid_area(
            natural
        )
        for width in (1, 5, 10, 14, 80):
            program = tools.b_tapemark(table, width)
            assert grid_width(program) <= max(width, 5)
            for marker in READINGS:
                assert _answers(program, table, range(len(table)), marker)


@pytest.mark.medium
def test_every_split_and_fold_answers() -> None:
    """Each number of column inputs, each fold width and depth, both readings."""
    n = 6
    table = f"{random.Random(6).getrandbits(1 << n):0{1 << n}b}"
    rows = {
        0,
        len(table) - 1,
        *(1 << k for k in range(n)),
        *(len(table) - 1 ^ 1 << k for k in range(n)),
    }
    lookup = input_weights(table, n)
    for split in range(n + 1):
        ops, cells = lockstep._plan(lookup, split)
        wide = max(x for x, _ in cells) + 1
        for fold in sorted({5, 7, wide, 2 * wide} - set(range(5))):
            for depth in (2, 5, 16):
                program = lockstep._folded(ops, cells, fold, depth)
                for marker in READINGS:
                    assert _answers(program, table, rows, marker), (split, fold, depth)


@pytest.mark.medium
@pytest.mark.parametrize("balance", [False, True])
def test_ignored_inputs_are_read_and_skipped(*, balance: bool) -> None:
    """Every row with each subset of four inputs ignored, both readings."""
    n = 4
    rng = random.Random(4)
    for used in range(1, 1 << n):
        entries = [rng.choice("01") for _ in range(1 << n)]
        table = "".join(entries[row & used] for row in range(1 << n))
        if len(set(table)) < 2:
            continue
        program = str(esolangs.generate("B-tapemark", table, balance=balance).source)
        for marker in READINGS:
            assert _answers(program, table, range(1 << n), marker)
