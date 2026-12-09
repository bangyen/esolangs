"""Every size-race candidate answers its tables when forced to ship.

A size race ships its shortest candidate unrun, so a candidate that rarely
wins is rarely executed: the Whitespace, CreativeScript v2 and APL wrong
answers all sat in one.  Each (call site, candidate) the corpus reaches is
forced to win on a spread of the tables that reach it, and the program it
shipped is run (every row to six inputs, then boundary rows).
"""

import random

import pytest

import esolangs
from esolangs import ExecutionLimits
from esolangs.registry import LANGUAGES
from tests.support.race_force import corpus, forced, hooked, race_outcomes
from tests.support.witness_tables import boundary_rows, row_bits

_LIMITS = ExecutionLimits(max_steps=2 * 10**7)
#: Tables run per forced outcome.
_PER = 40


def _generators() -> list[str]:
    return sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def _wrong_row(name: str, table: str, rng: random.Random) -> int | None:
    n = len(table).bit_length() - 1
    artifact = esolangs.generate(name, table)
    rows = range(len(table)) if n <= 6 else boundary_rows(table, rng)
    for row in rows:
        if artifact.evaluate(row_bits(row, n), limits=_LIMITS).answer != table[row]:
            return row
    return None


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "losing candidates that answer wrong: Unsquare shared route, bit~ nested "
    "branch, EGL one-input constant half (race-candidates campaign)"
)
@pytest.mark.parametrize("name", _generators())
def test_forced_race_candidates_answer(name: str) -> None:
    """Force each reached outcome; the shipped program answers every checked row."""
    rng = random.Random(name)
    tables = corpus(LANGUAGES[name].backend.max_inputs)
    with hooked() as races:
        outcomes = race_outcomes(
            races, lambda t: esolangs.generate(name, t), tables, _PER
        )
        for (site, index), reached in sorted(outcomes.items()):
            with forced(races, site, index):
                for table in reached:
                    races.clear()
                    try:
                        row = _wrong_row(name, table, rng)
                    except esolangs.GeneratorCapError:
                        continue
                    assert row is None, (name, site, index, row, table)
