"""| generator tests."""

import random

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.template import layout_fragments
from esolangs.languages.vertical_bar import generator
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.interpreter import run
from esolangs.languages.vertical_bar.tests.vertical_bar_model import state_after
from esolangs.languages.vertical_bar.walk import grid_walks
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import parity, row_bits


def _source(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    return fill_runs(
        generator._layout(table).source, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )


def _answer(table: str, row: int) -> str:
    io = ScriptedIO()
    run(_source(table, row), io)
    out = io.getvalue()
    return out[out.index("[") + 1]


def _settled(source: str, unwritten: int) -> int:
    """Return the cell under the pointer, checking the run ends standing still.

    One full pass past the program's width is enough to reach the final loop.
    """
    steps = 4 * len(source)
    before = state_after(source, steps, unwritten)
    for later in range(steps + 1, steps + 9):
        # Every cycle state keeps the pointer and tape: any stop reads alike.
        assert state_after(source, later, unwritten)[3:] == before[3:]
    return int(before[3] in before[4])


def test_every_small_table_is_right_on_every_row() -> None:
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = f"{code:0{1 << n}b}"
            for row in range(1 << n):
                assert _answer(table, row) == table[row], (table, row)


def test_answers_do_not_depend_on_the_tapes_start() -> None:
    rng = random.Random(1221)
    for n in (1, 2, 3, 4, 5):
        for _ in range(8):
            table = "".join(rng.choice("01") for _ in range(1 << n))
            for row in rng.sample(range(1 << n), min(4, 1 << n)):
                source = _source(table, row)
                for unwritten in (0, 1):
                    assert _settled(source, unwritten) == int(table[row])


def test_larger_tables_on_sampled_rows() -> None:
    rng = random.Random(1847)
    for n in (6, 8):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        for row in (0, 1, (1 << n) - 1, rng.randrange(1 << n)):
            assert _answer(table, row) == table[row]


def test_size_is_four_t_plus_sixteen_n_plus_fourteen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Parity's inputs interchange; this pins the table read at binary weights.
    monkeypatch.setattr(generator, "signed_sums", lambda _lookup: [])
    monkeypatch.setattr(generator, "chained_lookups", lambda *_: [])
    monkeypatch.setattr(generator, "grid_walks", lambda *_: [])
    for n in (1, 4, 7):
        assert len(generator.vertical_bar(parity(n))) == 4 * (1 << n) + 16 * n + 14
    # An ignored input costs four characters, two after the last read one.
    assert len(generator.vertical_bar("0011" * 4)) == 4 * 2 + 12 + 16 + 14 - 2


def _tree_source(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    return fill_runs(
        generator._tree(table).source, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)
    )


def test_the_balanced_tree_is_right_on_every_row() -> None:
    rng = random.Random(1222)
    for n in (1, 2, 3, 6):
        for code in range(1 << (1 << n)) if n < 3 else range(12):
            table = (
                f"{code:0{1 << n}b}"
                if n < 3
                else "".join(rng.choice("01") for _ in range(1 << n))
            )
            for row in range(1 << n):
                io = ScriptedIO()
                run(_tree_source(table, row), io)
                out = io.getvalue()
                assert out[out.index("[") + 1] == table[row], (table, row)


def test_the_balanced_tree_reads_no_unwritten_cell() -> None:
    """Both tapes take the same path into the same loop."""
    rng = random.Random(1223)
    for n in (2, 4, 5):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        for row in rng.sample(range(1 << n), 4):
            source = _tree_source(table, row)
            steps = 4 * len(source)
            for later in range(steps, steps + 8):
                assert (
                    state_after(source, later, 0)[:4]
                    == state_after(source, later, 1)[:4]
                )


def test_balance_takes_the_squarer_layout() -> None:
    rng = random.Random(1224)
    table = "".join(rng.choice("01") for _ in range(1 << 8))
    rows = str(esolangs.generate("Vertical bar", table, balance=True).source)
    # 2^8 leaves in 78 rows of 144 columns, against 2 rows of 2T+8n+8.
    assert [len(rows.split("\n")), max(map(len, rows.split("\n")))] == [78, 144]


def _filled(layout: str, row: int, n: int) -> str:
    return fill_runs(layout, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n))


def test_every_grid_walk_is_right_from_either_tape() -> None:
    rng = random.Random(1224)
    tables = ["01", "10", "0110", "0001"]
    # Ignored inputs at either end and inside, and two numbers' bits in step.
    tables += ["00110011", "00001111", "0101101001011010", "0000010100110111"]
    tables += [
        "".join(rng.choice("01") for _ in range(1 << n)) for n in (3, 4) for _ in "12"
    ]
    for table in tables:
        n = len(table).bit_length() - 1
        walks = [*grid_walks(table, n, generator._INPUT)]
        assert walks
        for walk in dict.fromkeys(layout_fragments(walk).source for walk in walks):
            for row in range(1 << n):
                source = _filled(walk, row, n)
                for unwritten in (0, 1):
                    assert _settled(source, unwritten) == int(table[row]), (walk, row)


def test_few_states_ship_a_grid_walk() -> None:
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 167),
        (lambda row: (row >> 6) & row & 63 > 0, 266),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        assert len(generator.vertical_bar(table)) == size
        for row in (0, 65, 2080, 4095):
            assert _answer(table, row) == table[row]
