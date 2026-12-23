"""Tests for the Emblema Boolean generator."""

import pytest

from tests.support.generator_support import evaluate_generated
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_dumps_its_answer(monkeypatch) -> None:
    """Both registers hold the answer at the halt, ignored inputs included."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert evaluate_generated("Emblema", table) == table
    from esolangs.languages.emblema import generator

    with monkeypatch.context() as patch:
        # Copying instead of halving: the index misses its rows.
        patch.setattr(generator, "_HALVE", "{!+!}")
        # Not symmetric, so the lookup and its halving ship.
        assert evaluate_generated("Emblema", "00100111") != "00100111"
    _check_shared_route()


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each test counts."""
    import esolangs
    from esolangs.languages.emblema.descriptor import PAIR
    from esolangs.languages.emblema.shared import shared_bounds, shared_emblema
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import narrow_automaton, parity

    # Parity and mod3_narrow count now: no two of these tables' inputs interchange.
    for table in (narrow_automaton(11, 4, 1), narrow_automaton(12, 4, 1)):
        template = esolangs.generate("Emblema", table)
        layout = shared_emblema(table)
        assert layout is not None
        assert template.source == layout.source
        assert evaluate_generated("Emblema", table) == table
        assert shared_bounds(template.source) == measure("Emblema", table, written=True)
    assert len(esolangs.generate("Emblema", narrow_automaton(16, 4, 1)).source) == 1579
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
