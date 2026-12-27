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
    _six_five_packed,
    _six_five_walk,
)
from esolangs.languages.six_five.walk import walked
from tests.generators.boolean_runners import _runner
from tests.support.witness_tables import dense as _dense

run_six_five = _runner("six_five")


def _full(n: int) -> tuple[int, ...]:
    return tuple(1 << n - 1 - i for i in range(n))


@pytest.mark.parametrize("n", range(1, 8))
def test_every_route_answers_every_row(n: int) -> None:
    rng = random.Random(n)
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
            *(route(_full(n), table) for route in (_six_five_walk, _six_five_packed)),
            *(route(weights, read) for route in (_six_five_walk, _six_five_packed)),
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
    monkeypatch.setattr(boolean, "_SIX_FIVE_MAX_LABEL", 11)
    assert boolean.six_five(table) == _six_five_walk(_full(6), table)
    assert _six_five_walk(_full(6), table).count("4") == 0


def test_every_four_answers_have_a_value() -> None:
    """A stored value plus 5 is a key where the last inputs' 5 and 6 find a 1."""
    keys = [_LABELS.index(key) for key in boolean._PACKED_ONES]
    add = {"5": 5, "6": 6, "2": -5, "9": -6}
    values = {
        answers: sum(add[token] for token in text)
        for answers, text in boolean._PACKED_TEXT.items()
    }
    assert len(values) == 16
    for answers, value in values.items():
        found = [value + 5 + shift in keys for shift in (0, 6, 5, 11)]
        assert found == [bit == "1" for bit in answers]
    # No mark is a stored value.
    marks = {boolean._SIX_FIVE_HOME, *boolean._SIX_FIVE_MARKS}
    assert not marks & set(values.values())


def test_six_five_keeps_an_operand_with_its_command() -> None:
    """``7``/``8`` take the next character, so a break never lands between."""
    program = "657812A"
    for width in range(2, 10):
        for line in _six_five(program, width).split("\n"):
            assert not line.endswith(("7", "8")), f"width {width} split an operand"


def test_marked_walk_stays_within_the_labels() -> None:
    """Loops give way to steps so every walk through 29 inputs has its labels."""
    for inputs in range(1, 28):
        loops = boolean._six_five_loops(inputs)
        assert inputs + loops + boolean._PACKED_LABELS <= boolean._SIX_FIVE_MAX_LABEL


def test_the_merges_end_every_one_in_a_class() -> None:
    """Every landing value of a 1 ends in a tested class, of a 0 outside them."""
    add = {"5": 5, "6": 6, "2": -5, "9": -6}
    for answers, text in boolean._PACKED_TEXT.items():
        for row, shift in enumerate((0, 6, 5, 11)):
            value = sum(add[token] for token in text) + 5 + shift
            for key, step in boolean._PACKED_MERGES:
                assert 0 <= key <= boolean._SIX_FIVE_MAX_LABEL
                value += 0 if value == key else step
            assert (value in boolean._PACKED_CLASSES) == (answers[row] == "1")
