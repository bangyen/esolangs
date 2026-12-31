"""| generator tests."""

import random

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import signed_sum
from esolangs.generation.template import layout_fragments
from esolangs.languages.vertical_bar import generator
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.interpreter import run
from esolangs.languages.vertical_bar.walk import grid_walk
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


@pytest.mark.medium  # 4.3 s on CI (weekly 53021055816): every row of every small table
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


def test_the_balanced_layout_is_the_squarest_route() -> None:
    """Row pages at a random n=8; at n=8 parity the walk, 54 wide, not a sum."""
    table = format(random.Random(1847).getrandbits(256), "0256b")
    source = esolangs.generate("Vertical bar", table, balance=True).source
    assert source in {drawn.source for drawn in generator._layouts(table)}
    even = "".join(str(1 - row.bit_count() % 2) for row in range(256))
    drawn = esolangs.generate("Vertical bar", even, balance=True).source
    assert max(map(len, drawn.split("\n"))) == 54
    assert _dumps(drawn, even) == {answer: {dump} for answer, dump in DUMPS.items()}


@pytest.mark.medium  # 7.5 s on CI (weekly 53021055816): an n=12 grid walk
def test_few_states_ship_a_grid_walk() -> None:
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert grid_area(generator.vertical_bar(table)) == 700
    for row in (0, 65, 2080, 4095):
        assert _answer(table, row) == table[row]


def test_banded_pages_pack_the_detours() -> None:
    """Random n=8: four pages, the six other detours and the sweep in bands."""
    table = format(random.Random(1847).getrandbits(256), "0256b")
    banded = generator._banded(table, list(range(8)), 8)
    assert banded is not None
    assert grid_area(banded.source) == 1672
    for row in (0, 1, 85, 170, 254, 255):
        assert _answer(table, row) == table[row]


def test_row_pages_climb_two_stems() -> None:
    """Random n=8: eight pages a row each, 71 wide, in 18 rows; every row answers."""
    table = format(random.Random(1847).getrandbits(256), "0256b")
    drawn = generator._rowpages(table, list(range(8)), 8)
    assert drawn is not None
    assert grid_area(drawn.source) == grid_area(generator.vertical_bar(table)) == 1278
    for row in range(256):
        io = ScriptedIO()
        run(fill_runs(drawn.source, TEMPLATE_CHAR, [PAIR] * 8, row_bits(row, 8)), io)
        out = io.getvalue()
        assert out[out.index("[") + 1] == table[row], row


def test_row_pages_place_ignored_inputs() -> None:
    """A slot of an input the table ignores keeps its place among the read ones.

    Leading ones go on the lane's landing, the others in the head or a band.
    """
    table = format(random.Random(1847).getrandbits(128), "0128b")
    for used in ([1, 2, 3, 4, 5, 6, 7], [0, 1, 2, 4, 5, 6, 7], [1, 2, 4, 5, 6, 7, 8]):
        n = used[-1] + 1
        drawn = generator._rowpages(table, used, n)
        assert drawn is not None, used
        lifted = "".join(
            table[int("".join(str(row >> (n - 1 - i) & 1) for i in used), 2)]
            for row in range(1 << n)
        )
        assert _dumps(drawn.source, lifted) == {a: {d} for a, d in DUMPS.items()}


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


@pytest.mark.medium  # 5.6 s on CI (weekly 53021055816): every route at n=3, 5, 8
def test_every_route_ends_in_the_same_two_dumps() -> None:
    """Whatever the route, table and n, the run ends in the corner's two loops."""
    drawn = []
    for n in (3, 5, 8):
        rng = random.Random(1847)
        for code in range(0, 256, 17) if n == 3 else range(2):
            random_table = "".join(rng.choice("01") for _ in range(1 << n))
            table = f"{code:08b}" if n == 3 else random_table
            used = list(range(n))
            whole = [1 << i for i in reversed(used)]
            for clear in (True, False):
                routes = [
                    generator._drawn(whole, table, clear=clear),
                    generator._banded(table, used, n, clear=clear),
                    generator._rowpages(table, used, n, clear=clear),
                ]
                assert [at is None for at in routes] == [False, False, n < 7]
                drawn += [(layout.source, table) for layout in routes if layout]
        table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << n))
        walk = grid_walk(table, list(range(n)), n, generator._INPUT)
        assert walk is not None
        drawn.append((layout_fragments(walk).source, table))
    for source, table in drawn:
        assert _dumps(source, table) == {bit: {DUMPS[bit]} for bit in set(table)}
