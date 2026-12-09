"""Every generator answers the checked rows of run-structured tables.

A size race ships its shortest candidate without running it, so a wrong
fold or prefix ships whenever it is shorter, and random tables rarely make
it shorter.  These tables do: see :func:`structured`.  A wrong candidate
has answered a whole span wrong, so rows beside each change and a few at
random catch it at a quarter of the cost of every row (slow interpreters
run 30-100 ms a row).
"""

import random

import pytest

import esolangs
from esolangs import ExecutionLimits
from esolangs.registry import LANGUAGES
from tests.support.witness_tables import boundary_rows, row_bits, structured

#: A step cap per row: a structured row runs far below it everywhere.
_LIMITS = ExecutionLimits(max_steps=2 * 10**7)


def _generators() -> list[str]:
    return sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def check_structured_rows(name: str, n: int) -> int:
    """Return how many tables built; fail on the first wrong answer."""
    rng, built = random.Random(f"{name}:{n}"), 0
    for table in structured(n):
        try:
            artifact = esolangs.generate(name, table)
        except esolangs.GeneratorCapError:
            continue
        built += 1
        for row in boundary_rows(table, rng):
            answer = artifact.evaluate(row_bits(row, n), limits=_LIMITS).answer
            assert answer == table[row], (name, n, row, table)
    return built


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "wrong answers on run tables: Whitespace and CreativeScript v2 one-run "
    "fold (91f180836), APL ignored-input prefix (0af5dac0d)"
)
@pytest.mark.parametrize("name", _generators())
def test_structured_tables_answer_the_checked_rows(name: str) -> None:
    """Eight inputs, and ten, where CreativeScript v2's fold first broke."""
    cap = LANGUAGES[name].backend.max_inputs
    for n in (8, 10):
        if cap is None or n <= cap:
            check_structured_rows(name, n)
