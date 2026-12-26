"""The function-built lookup: every block length, ignored ports and its price."""

import random

import pytest

from esolangs.generation.grid import grid_width
from esolangs.languages.circuit_diagram.generator import (
    _essential_table,
    circuit_diagram,
)
from esolangs.languages.circuit_diagram.generator.folded_table import (
    best_room,
    folded_tables,
    worst_bounds,
)
from esolangs.languages.circuit_diagram.tests.execution import execute


def _random(n: int, seed: int) -> str:
    return f"{random.Random(seed).getrandbits(1 << n):0{1 << n}b}"


@pytest.mark.medium
def test_every_block_length_reads_past_ignored_ports() -> None:
    for kept in (
        [0, 1, 2, 3, 4],
        [1, 2, 4, 5, 7],
        [0, 3, 4, 5, 6],
        [2, 3, 5, 6, 7],
        [0, 1, 3, 4, 6, 7],
    ):
        core = _random(len(kept), 3)
        ports = kept[-1] + 1 + (kept[0] == 0 and kept[-1] == 6)
        table = "".join(
            core[int("".join(f"{row:0{ports}b}"[i] for i in kept), 2)]
            for row in range(1 << ports)
        )
        assert _essential_table(table, ports) == (kept, core)
        lookups = folded_tables(core, kept, ports)
        assert len(lookups) == 5
        for lookup in lookups:
            code = lookup.render()
            assert lookup.bounds() == (code.count("\n") + 1, grid_width(code))
            execute(table, code, range(0, 1 << ports, 1 if ports == 5 else 7))


def test_a_wrong_coefficient_is_caught() -> None:
    """The positive control: one changed letter changes an answer.

    The last letter: the first four wires are never read.
    """
    table = _random(4, 1)
    code = folded_tables(table, range(4), 4)[0].render()
    broken = "-c-".join(code.rsplit("-b-", 1))
    assert broken != code
    with pytest.raises(AssertionError):
        execute(table, broken)


@pytest.mark.medium
def test_wider_rooms_shorten_the_drawing() -> None:
    table = _random(9, 4)
    heights = []
    for room in (None, 40, 80):
        lookup = folded_tables(table, range(9), 9, room=room)[3]
        heights.append(lookup.bounds()[0])
        execute(table, lookup.render(), (0, 1, 255, 511))
    assert heights == sorted(heights, reverse=True)
    assert len(set(heights)) == 3


@pytest.mark.medium
def test_worst_price_bounds_smaller_supports() -> None:
    def price(inputs: int, ports: int) -> int:
        sizes = []
        for block in range(1, min(5, inputs) + 1):
            room = best_room(inputs, ports, block, queued=True)
            height, width = worst_bounds(inputs, ports, block, room, queued=True)
            sizes.append(height * width)
        return min(sizes)

    for n in range(3, 21):
        assert max(price(m, n) for m in range(3, n + 1)) == price(n, n)


def test_lookup_replaces_the_fold_on_random_tables_only() -> None:
    assert "{" in circuit_diagram(_random(6, 0)).split("\n", 1)[0]
    conjunction = "0" * 15 + "1"
    assert len(circuit_diagram(conjunction)) < 513
    execute(conjunction, circuit_diagram(conjunction))


@pytest.mark.medium
def test_worst_rectangle_is_attained() -> None:
    """Exhaustive maxima 10, 44 and 270 cells; Random(0) attains F from n=4."""

    def area(code: str) -> int:
        return (code.count("\n") + 1) * grid_width(code)

    for n, most in ((1, 10), (2, 44), (3, 270)):
        size = 1 << n
        tables = (f"{v:0{size}b}" for v in range(1 << size))
        assert max(area(circuit_diagram(table)) for table in tables) == most
    for n in range(4, 13):
        bounds = []
        for block in range(1, min(5, n) + 1):
            room = best_room(n, n, block, queued=True)
            height, width = worst_bounds(n, n, block, room, queued=True)
            bounds.append(height * width)
        assert area(circuit_diagram(_random(n, 0))) == min(bounds), n
