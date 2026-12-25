"""Tubes generator: the lookup, the plane and the walk answer every row."""

from random import Random

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator
from esolangs.languages.tubes.walk import walk
from tests.support.evaluation import _evaluate


def test_walks_answer_with_the_way_in_on_one_row_or_wound() -> None:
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


def test_every_plane_answers_every_row() -> None:
    """Each shape runs, though only one ships; input 3 of the second is ignored."""
    dense = format(Random(1847).getrandbits(128), "0128b")
    spread = "".join(dense[row >> 5 << 4 | row & 15] for row in range(256))
    for table, n in ((dense, 7), (spread, 8)):
        lookup = input_weights(table, n)
        planes = [generator._plane(lookup, 1 << side) for side in range(1, 7)]
        drawn = [plane for plane in planes if plane is not None]
        assert len(drawn) >= 3
        for program in drawn:
            assert _evaluate("Tubes", program, inputs=n) == table
