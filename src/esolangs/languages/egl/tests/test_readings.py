"""Generated EGL answers whether ``x``'s "user defined value" is a code or a digit.

Programs act on a read's parity only, which 48/49 and 0/1 share: a guard
toggles a flag once a unit, or mirrors the pointer's row once a unit.
"""

import pytest

from esolangs.generation.projection import input_weights
from esolangs.languages.egl import generator
from esolangs.languages.egl.interpreter import run
from tests.support.readings import READINGS, read_value, reading, tables, wrong_rows


def _routes(table: str) -> dict[str, str]:
    """Every route the race weighs, built on its own."""
    n = len(table).bit_length() - 1
    lookup = input_weights(table, n)
    found = {
        "looked up": generator._looked_up(lookup),
        "stacked": generator._stacked(lookup),
        "summed": generator._summed(lookup),
        "walked": generator._walked(table, n),
        "mirrored": generator._mirrored(lookup),
    }
    return {name: source for name, source in found.items() if source is not None}


@pytest.mark.medium
@pytest.mark.parametrize("which", READINGS)
def test_generated_programs_answer_under_both_readings(
    which: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every row through n = 3 and sampled rows of random tables to n = 9."""
    assert read_value(which, monkeypatch) == (49 if which == "code" else 1)
    with reading(which, monkeypatch):
        for table in tables({4: 4, 5: 3, 6: 2, 8: 2, 9: 1}):
            source = generator.egl(table)
            assert wrong_rows(source, table, run, rows=16) == [], table


@pytest.mark.slow
@pytest.mark.parametrize("which", READINGS)
def test_every_route_answers_under_both_readings(
    which: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The race hides losing routes, so each is run on its own, walked
    mirrors too (n = 9 has two inputs past the six mirrored and the last)."""
    seen = set()
    with reading(which, monkeypatch):
        for table in [*tables({4: 3, 5: 2, 9: 1}), "0111" * 4, "0" * 15 + "1"]:
            if len(set(table)) < 2:
                continue
            for name, source in _routes(table).items():
                seen.add(name)
                assert wrong_rows(source, table, run, rows=8) == [], (name, table)
    assert seen == {"looked up", "stacked", "summed", "walked", "mirrored"}
