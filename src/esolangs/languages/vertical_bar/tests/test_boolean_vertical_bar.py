"""| generator tests."""

import random
from functools import cache

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import signed_sum
from esolangs.languages.vertical_bar import generator
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import parity, row_bits


@cache
def _layout(table: str) -> str:
    return generator._layout(table).source


def _source(table: str, row: int) -> str:
    n = len(table).bit_length() - 1
    return fill_runs(_layout(table), TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n))


def _answer(table: str, row: int) -> str:
    io = ScriptedIO()
    run(_source(table, row), io)
    out = io.getvalue()
    return out[out.index("[") + 1]


def test_every_small_table_is_right_on_every_row() -> None:
    for n in (1, 2, 3):
        for code in range(1 << (1 << n)):
            table = f"{code:0{1 << n}b}"
            for row in range(1 << n):
                assert _answer(table, row) == table[row], (table, row)


def test_larger_tables_on_sampled_rows() -> None:
    rng = random.Random(1847)
    for n in (6, 8):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        for row in (0, 1, (1 << n) - 1, rng.randrange(1 << n)):
            assert _answer(table, row) == table[row]


def test_a_sum_costs_five_columns_an_output() -> None:
    """Two rows: two characters an output written, and three to sweep it."""
    for n in (4, 7):
        summed = signed_sum(parity(n), n)
        assert summed is not None
        weights = sum(map(abs, summed.weights)), len(summed.outputs)
        assert weights == (n, n + 1)
        # A negative weight goes back down: 5 more.  Then the sweep's ends, the corner.
        negative = sum(weight < 0 for weight in summed.weights)
        width = 10 * n + 5 * negative + 5 * (n + 1) + 5 + 10
        assert grid_area(generator.vertical_bar(parity(n))) == 2 * width


def test_no_program_has_a_blank_cell() -> None:
    """The page's grid is all instructions: every row is full, with no space."""
    rng = random.Random(1847)
    tables = [f"{code:04b}" for code in range(16)]
    tables += ["".join(rng.choice("01") for _ in range(1 << n)) for n in (5, 8)]
    for table in tables:
        for balance in (False, True):
            source = esolangs.generate("Vertical bar", table, balance=balance).source
            rows = source.split("\n")
            assert " " not in source, table
            assert len(set(map(len, rows))) == 1, table


def _dumps(layout: str, table: str) -> dict[str, set[str]]:
    n = len(table).bit_length() - 1
    seen: dict[str, set[str]] = {}
    for row in range(1 << n):
        io = ScriptedIO()
        run(fill_runs(layout, TEMPLATE_CHAR, [PAIR] * n, row_bits(row, n)), io)
        seen.setdefault(table[row], set()).add(io.getvalue())
    return seen


#: The one final dump of each answer, at every table and n.
DUMPS = {
    "0": "Tape: [0]\nCounter: 0 8\nDirection: right",
    "1": "Tape: [1]\nCounter: 0 4\nDirection: right",
}


def test_every_route_ends_in_the_same_two_dumps() -> None:
    """Whatever the route, table and n, the run ends in the corner's two loops."""
    drawn = []
    for n in (3, 5, 8):
        rng = random.Random(1847)
        for code in range(0, 256, 17) if n == 3 else range(2):
            random_table = "".join(rng.choice("01") for _ in range(1 << n))
            table = f"{code:08b}" if n == 3 else random_table
            drawn += [
                (layout.source, table) for layout in generator._filled_layouts(table)
            ]
    for source, table in drawn:
        assert _dumps(source, table) == {bit: {DUMPS[bit]} for bit in set(table)}
