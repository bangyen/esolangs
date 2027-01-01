"""Generated Decleq answers whether "Set b to user input" stores a code or a digit.

A read is the address of a cell whose value, less 1, it gets: cells 0 and 48
hold 0 or less and cells 1 and 49 an address, so 0 and 48 branch one way and
1 and 49 the other (:data:`~esolangs.languages.decleq.generator._READ_AT`).
"""

import pytest

from esolangs.generation.projection import input_weights, signed_lookups
from esolangs.languages.decleq import generator
from esolangs.languages.decleq.interpreter import run
from tests.support.readings import READINGS, read_value, reading, tables, wrong_rows


def _routes(table: str) -> dict[str, str]:
    """Every route the race weighs, built on its own."""
    n = len(table).bit_length() - 1
    essential = generator.essential_inputs(table, n)
    reduced = generator.read_at(table, essential, n)
    found = {"tree": generator._CodeBuilder(reduced, n, essential).build()}
    if walked := generator._walked(table, n, essential):
        found["walk"] = walked
    if len(reduced) > generator._WORD_ROWS:
        found["words"] = generator._WordLookup(n, essential).emit(reduced)
        if looped := generator._loop_words(reduced, n, essential):
            found["loop words"] = looped
    for at, lookup in enumerate(signed_lookups(input_weights(table, n))):
        found[f"signed {at}"] = generator._SignedBuilder(
            reduced, n, essential, lookup
        ).build()
    return found


@pytest.mark.slow
@pytest.mark.parametrize("which", READINGS)
def test_generated_programs_answer_under_both_readings(
    which: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every row through n = 3 and sampled rows of random tables to n = 6."""
    assert read_value(which, monkeypatch) == (49 if which == "code" else 1)
    with reading(which, monkeypatch):
        for table in tables({4: 2, 5: 2, 6: 1}):
            source = generator.decleq(table)
            assert wrong_rows(source, table, run, rows=8) == [], table


@pytest.mark.slow
@pytest.mark.parametrize("which", READINGS)
def test_every_route_answers_under_both_readings(
    which: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The race hides losing routes, so each is run on its own."""
    seen = set()
    with reading(which, monkeypatch):
        for table in [*tables({4: 3, 5: 2, 6: 1, 8: 1}), "0" * 31 + "1", "01" * 32]:
            if len(set(table)) < 2:
                continue
            for name, source in _routes(table).items():  # words count to 3 * 2**16
                seen.add(name.split()[0])
                assert wrong_rows(source, table, run, rows=8) == [], (name, table)
    assert seen == {"tree", "walk", "words", "loop", "signed"}
