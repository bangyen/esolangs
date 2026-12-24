"""Tubes generator: the shared-subtable diagram route."""

from random import Random
from unittest.mock import patch

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator
from esolangs.languages.tubes.walk import walk
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    assert_halves_in_step,
    evaluate_generated,
)


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables() -> None:
    """A narrow table's diagram is 192 cells, its lookup 1,284; a walk ships."""
    table = _narrow(8)
    diagram = generator._diagram(table)
    assert diagram is not None
    assert grid_area(diagram) == 192
    with patch.object(generator, "walk", return_value=None):
        assert esolangs.generate("Tubes", table).source == diagram
    assert evaluate_generated("Tubes", table) == table
    assert_analysis_complement("Tubes", "subtree_ids", "01")
    _check_walks()


def _check_walks() -> None:
    """Walks answer every row, with the way in on one row or wound."""
    for rule in (
        lambda row: row & row >> 1 > 0,
        lambda row: row & 5 == 5,
        lambda row: "01011" in f"{row:06b}",
        lambda row: row % 5 == 0,
    ):
        for n in (3, 6):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            if len({*table}) == 1:
                continue
            found = machine(table)
            assert found is not None
            code = walk(found, n)
            assert code is not None
            for row in range(1 << n):
                output = esolangs.run("Tubes", code, stdin=f"{row:0{n}b}").unwrap()
                assert output.output == table[row], (n, row)
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert grid_area(str(esolangs.generate("Tubes", adjacent).source)) == 132


def test_every_pair_encoding_reads_either_row() -> None:
    """Each of the six encodings runs every row, though only one ships."""
    table = format(Random(1847).getrandbits(128), "0128b")
    lookup = input_weights(table, 7)
    choices = generator._pairings(table)
    assert len(choices) == 6
    for choice in choices:
        with patch.object(generator, "_pairings", return_value=[choice]):
            program = generator._plane(lookup, 8, paired=True)
        assert program is not None
        assert _evaluate("Tubes", program, inputs=7) == table
    assert generator._plane(input_weights("0011" * 32, 7), 8, paired=True) is None


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Tubes", 350)
