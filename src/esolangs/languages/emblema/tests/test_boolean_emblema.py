"""Tests for the Emblema Boolean generator."""

import pytest

import esolangs
from esolangs.languages.emblema import generator
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.shared import shared_bounds, shared_emblema
from tests.proofs.measurement import measure
from tests.support.generator_support import assert_halves_in_step, evaluate_generated
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import narrow_automaton, parity


@pytest.mark.medium
def test_every_row_dumps_its_answer(monkeypatch) -> None:
    """Both registers hold the answer at the halt, ignored inputs included."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert evaluate_generated("Emblema", table) == table
    with monkeypatch.context() as patch:
        # Copying instead of halving: the index misses its rows.
        patch.setattr(generator, "_HALVE", "{!+!}")
        # Not symmetric, so the lookup and its halving ship.
        assert evaluate_generated("Emblema", "00100111") != "00100111"


# Parity and mod3_narrow count now: no two of these tables' inputs interchange.
# Split by arity, check and rows: together they take 17 s of CPU, past the
# limit on a loaded machine.
@pytest.mark.medium
@pytest.mark.parametrize("n", [11, 12])
def test_the_shared_route_ships_and_answers(n: int) -> None:
    table = narrow_automaton(n, 4, 1)
    layout = shared_emblema(table)
    assert layout is not None
    assert esolangs.generate("Emblema", table).source == layout.source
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
    assert len(esolangs.generate("Emblema", narrow_automaton(16, 4, 1)).source) == 580
    # Positive control: the last level's first test removed, parity misanswers.
    layout = shared_emblema(parity(6))
    assert layout is not None
    cut = layout.source.replace("+on", "+", 1)
    answers = ""
    for row in range(64):
        source = cut
        for k in range(6):
            source = source.replace("$$", PAIR[row >> (5 - k) & 1], 1)
        output = esolangs.run("Emblema", source).unwrap().output
        answers += esolangs.read_answer("Emblema", output)
    assert answers != parity(6)


@pytest.mark.parametrize(
    ("table", "side"),
    [("0001", 12), ("".join(str(row.bit_count() % 2) for row in range(128)), 32)],
)
def test_balance_tries_every_useful_width(table: str, side: int) -> None:
    """From width 16 to 2 sqrt(length) these were 15 and 37."""
    from esolangs.generation.wrap import balance_score

    program = esolangs.generate("Emblema", table, balance=True)
    assert balance_score(program.source)[0] <= side


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Emblema", 505)
