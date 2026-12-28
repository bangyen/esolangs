"""Covers :mod:`esolangs.languages.six_five.generator`."""

import random

import pytest

from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.wrap import _six_five
from esolangs.languages.six_five import generator as boolean
from esolangs.languages.six_five.generator import (
    _LABELS,
    _six_five_adjacent,
    _six_five_packed,
    _six_five_spaced,
    _six_five_walk,
)
from esolangs.languages.six_five.interpreter import run
from esolangs.languages.six_five.walk import walked
from esolangs.runtime.io import ScriptedIO
from tests.generators.boolean_runners import _runner
from tests.support.witness_tables import dense as _dense

run_six_five = _runner("six_five")


def _full(n: int) -> tuple[int, ...]:
    return tuple(1 << n - 1 - i for i in range(n))


@pytest.mark.parametrize("n", range(1, 8))
def test_every_route_answers_every_row(n: int) -> None:
    rng = random.Random(n)
    routes = (_six_five_walk, _six_five_packed, _six_five_spaced)
    rules = [
        lambda _: False,
        lambda _: True,
        # Few states whatever n: the loop's own kind.
        lambda row: "11" in f"{row:0{n}b}",
        # The first and last inputs, where there are others, are ignored.
        lambda row: (row & (1 << n - 1) - 1) >> 1 & 5 == 1,
        lambda row: row >> n // 2 < row & (1 << n // 2) - 1,
        lambda _: rng.random() < 0.5,
    ]
    for rule in rules:
        table = "".join("01"[rule(row)] for row in range(1 << n))
        weights, read = input_weights(table, n)
        sums = signed_sums(WeightedLookup(weights, read))
        programs = [
            boolean.six_five(table),
            walked(table, n, 35, _LABELS),
            *(route(_full(n), table) for route in routes),
            *(route(weights, read) for route in routes),
            *(_six_five_adjacent(weights, read, loops) for loops in range(n)),
            *(_six_five_walk(summed.weights, summed.outputs) for summed in sums),
        ]
        for program in filter(None, programs):
            for row, bit in enumerate(table):
                assert run_six_five(program, list(f"{row:0{n}b}")) == bit


def test_the_plain_walk_takes_over_past_the_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Past 29 inputs only the walk that needs no label is left."""
    table = _dense(6)
    monkeypatch.setattr(boolean, "signed_sums", lambda _: [])
    assert boolean.six_five(table) == _six_five_packed(_full(6), table)
    # The adjacent walk needs 4 labels here, the spaced one 10.
    monkeypatch.setattr(boolean, "_SIX_FIVE_MAX_LABEL", 3)
    assert boolean.six_five(table) == _six_five_walk(_full(6), table)
    assert _six_five_walk(_full(6), table).count("4") == 0


_BOOKS = (boolean._FREE_BOOK, boolean._TORUS)
_ADD = {"5": 5, "6": 6, "2": -5, "9": -6}


@pytest.mark.parametrize("book", _BOOKS)
def test_no_mark_is_a_stored_value(book) -> None:
    values = {sum(_ADD[token] for token in text) for text in book.text.values()}
    assert len(values) == 16
    assert values == set(book.values.values())
    assert not {book.home, *book.marks} & values


def test_six_five_keeps_an_operand_with_its_command() -> None:
    """``7``/``8`` take the next character, so a break never lands between."""
    program = "657812A"
    for width in range(2, 10):
        for line in _six_five(program, width).split("\n"):
            assert not line.endswith(("7", "8")), f"width {width} split an operand"


@pytest.mark.parametrize("book", _BOOKS)
def test_marked_walk_stays_within_the_labels(book) -> None:
    """Loops give way to steps so every walk through 29 inputs has its labels."""
    for inputs in range(1, 30):
        loops = boolean._six_five_loops(inputs, book, 6)
        assert inputs + loops + 6 <= boolean._SIX_FIVE_MAX_LABEL


def _decode(steps, value: int) -> int:
    for key, step, only in steps:
        if key is None or (value == key) == only:
            value += step
    return value


@pytest.mark.parametrize("book", _BOOKS)
@pytest.mark.parametrize("one", [30, 31, 32, 33])
def test_every_landing_decodes_right(book, one: int) -> None:
    """Each of the 64 landings goes to ``one`` exactly where it answers 1."""
    steps = book.decoders[one]
    assert all(
        key is None or 0 <= key <= boolean._SIX_FIVE_MAX_LABEL for key, _, _ in steps
    )
    assert all(only or step in boolean._TOKEN for _, step, only in steps)
    for answers, value in book.values.items():
        for row, shift in enumerate((0, 6, 5, 11)):
            landed = _decode(steps, value + shift)
            assert (landed == one) == (answers[row] == "1"), (answers, row)


def _row_reads(program: str, n: int, row: int) -> tuple[str, int]:
    feed = ScriptedIO(f"{row:0{n}b}")
    run(program, feed)
    return feed.getvalue(), feed.reads


@pytest.mark.parametrize("book", _BOOKS)
# n = 12 took 3.02-4.13 s in weekly costs (run 52408973100), past fast.
@pytest.mark.parametrize("n", [3, 5, 8, 10, pytest.param(12, marks=pytest.mark.medium)])
def test_every_codebook_program_answers_its_rows(book, n: int) -> None:
    """Every variant, the fewest and most loops, and the spaced walk answer right.

    Every row at n<=8 and 32 sampled above, each reading all n inputs.
    """
    rng = random.Random(n)
    table = "".join(rng.choice("01") for _ in range(1 << n))
    weights = _full(n)
    programs = [
        boolean._six_five_adjacent(weights, table, loops, book, variant)
        for variant in boolean._VARIANTS
        for loops in sorted({0, n - 2})
    ]
    programs.append(boolean._six_five_spaced(weights, table, book))
    assert all(programs)
    rows = range(1 << n) if n <= 8 else rng.sample(range(1 << n), 32)
    for program in programs:
        for row in rows:
            assert _row_reads(program, n, row) == (table[row], n)
