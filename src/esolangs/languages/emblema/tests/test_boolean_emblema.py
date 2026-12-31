"""Tests for the Emblema Boolean generator."""

import pytest

import esolangs
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.generator import _on_a, _self_halted
from esolangs.languages.emblema.shared import shared_bounds, shared_emblema
from tests.proofs.measurement import measure
from tests.support.generator_support import evaluate_generated
from tests.support.witness_tables import narrow_automaton, parity


# Parity and mod3_narrow count now: no two of these tables' inputs interchange.
# Split by arity, check and rows: together they take 17 s of CPU, past the
# limit on a loaded machine.
@pytest.mark.medium
@pytest.mark.parametrize("n", [11, 12])
def test_the_shared_route_ships_and_answers(n: int) -> None:
    table = narrow_automaton(n, 4, 1)
    layout = shared_emblema(table, [*range(n)])
    assert layout is not None
    # Its last line halts itself, with a current.
    shipped = esolangs.generate("Emblema", table).source
    assert shipped == _on_a(_self_halted(layout)).source != layout.source
    assert evaluate_generated("Emblema", table) == table


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "rows", "worst"),
    [
        (11, range(1 << 11), True),
        (12, range(1 << 11), False),
        (12, range(1 << 11, 1 << 12), True),
    ],
)
def test_the_shared_routes_bounds_are_exact(
    n: int, rows: range, *, worst: bool
) -> None:
    """No row passes the bounds, and the half with the worst row meets both."""
    table = narrow_automaton(n, 4, 1)
    bounds = shared_bounds(esolangs.generate("Emblema", table).source)
    steps, bits = measure("Emblema", table, written=True, rows=rows)
    assert steps <= bounds[0]
    assert bits <= bounds[1]
    assert not worst or (steps, bits) == bounds


@pytest.mark.medium
def test_each_test_of_the_shared_route_counts() -> None:
    assert len(esolangs.generate("Emblema", narrow_automaton(16, 4, 1)).source) == 803
    # Positive control: the last level's first test removed, parity misanswers.
    layout = shared_emblema(parity(6), [*range(6)])
    assert layout is not None
    cut = layout.source.replace("+on", "+", 1)
    answers = ""
    for row in range(64):
        source = cut
        for k in range(6):
            source = source.replace("$", PAIR[row >> (5 - k) & 1], 1)
        output = esolangs.run("Emblema", source).unwrap().output
        answers += esolangs.read_answer("Emblema", output)
    assert answers != parity(6)
