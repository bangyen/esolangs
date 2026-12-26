"""Tests for the Vines Boolean generator: its two forms of cells."""

from itertools import product

import pytest

from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _drawn, _grid
from tests.support.execution import run_observed as run


def _answer(source: str, n: int, row: int) -> str:
    bits = iter(f"{row:0{n}b}")
    program = "".join(PAIR[int(next(bits))] if ch == "$" else ch for ch in source)
    return run("Vines", program).output[-1]


def _check(source: str, table: str, rows=None) -> None:
    """Run the template's rows, all of them by default."""
    n = len(table).bit_length() - 1
    for row in range(1 << n) if rows is None else rows:
        assert _answer(source, n, row) == PAIR[int(table[row])], row


@pytest.mark.medium
def test_both_cell_forms_answer_every_row() -> None:
    """A cell a row, and three cells for four rows, with every kind of quarter."""
    for table in (
        "0110",
        "01101000",
        "01101001100101100111010010001110",
        "0" * 40 + "1" + "0" * 20 + "101",
    ):
        for thirds, over in product((False, True), repeat=2):
            grid = _grid(table, thirds=thirds, over=over)
            assert grid is not None
            _check(_drawn(*grid).source, table)


def test_ignored_seeds_at_the_right_leave_the_slant_a_plain_stem() -> None:
    """Six inputs and four ignored, whose seeds alone reach farthest right.

    The vine over the reader rose one row, so its ``\\`` stood left above its
    seed and made it a digit of the memory size: 1,118 cells, not 68, and 128
    rows answered 0.
    """
    f = "1000000001011100000010000011100001010001011001110111110000111110"
    table = "".join(f[row >> 4] for row in range(1 << 10))
    grid = _grid(table, thirds=False, over=True)
    assert grid is not None
    source = _drawn(*grid).source
    _check(source, table, [row << 4 for row in range(48, 64)])


def test_a_climb_spelled_differently_by_each_race_still_builds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each length race between two spellings picks the other side next time.

    The band of rows below the branch was sized by one spelling of a pair's
    climb and drawn with another, so the climb's ``o`` column ran into the
    branch: AssertionError in ``_put``.
    """
    import builtins
    from itertools import count

    from esolangs.languages.vines import generator

    flips = count()

    def alternating(*given, key=None, **rest):
        items = list(given[0]) if len(given) == 1 else list(given)
        if key is len and len(items) == 2 and all(isinstance(i, str) for i in items):
            return items[next(flips) % 2]
        return builtins.min(items, key=key, **rest)

    monkeypatch.setattr(generator, "min", alternating, raising=False)
    table = (
        "0000100000010110101010001110001000100011011000101111100111001011"
        "0000000101011001110001010011100101111001101010001001101011100111"
        "0100110110000001110101001100000011000111100100101111011100100010"
        "1011101111100000001111000000010100111011001011111100011101110110"
    )
    for start in range(4):
        flips = count(start)
        assert _grid(table, thirds=False, over=True) is not None
