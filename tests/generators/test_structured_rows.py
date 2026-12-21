"""Every generator answers the checked rows of run-structured tables.

A size race ships its shortest candidate without running it, so a wrong
fold or prefix ships whenever it is shorter, and random tables rarely make
it shorter.  These tables do: see :func:`structured`.  A wrong candidate
has answered a whole span wrong, so rows beside each change and a few at
random catch it at a quarter of the cost of every row (slow interpreters
run 30-100 ms a row).
"""

import random
import time
from typing import Any

import pytest

import esolangs
from esolangs import ExecutionLimits
from esolangs.registry import LANGUAGES
from tests.support.witness_tables import (
    boundary_rows,
    narrow_automaton,
    row_bits,
    structured,
)

#: A step cap per row: a structured row runs far below it everywhere.
_LIMITS = ExecutionLimits(max_steps=2 * 10**7)
#: A table whose first row runs over a second stops after six rows: rows of
#: ~10^6 steps (~2 s) overran the weekly ceiling (1,800 s) on both tests below.
_SLOW_ROW = 1.0
_SLOW_ROWS = 6


def _check_rows(
    artifact: Any, table: str, n: int, rows: list[int], *label: object
) -> None:
    """Fail on the first wrong row; a slow first row cuts the rest short."""
    slow = False
    for i, row in enumerate(rows):
        if slow and i >= _SLOW_ROWS:
            return
        start = time.perf_counter()
        answer = artifact.evaluate(row_bits(row, n), limits=_LIMITS).answer
        assert answer == table[row], (*label, row)
        slow = slow or (not i and time.perf_counter() - start > _SLOW_ROW)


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
        _check_rows(artifact, table, n, boundary_rows(table, rng), name, n, table)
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


#: (inputs, states, seed): few distinct subtables a level, where routes that
#: share subtables win.  Sixteen inputs take some interpreters a minute a row.
_NARROW = ((13, 8, 0), (14, 4, 1), (14, 12, 5), (14, 26, 2))
#: Enough shared subtables that names outgrow one character, which a line
#: break once split: this one is also wrapped.
_WIDEST = 26


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "wrong answers shipped only from n=14: a shared route's last-level move "
    "order (92ced316d)"
)
@pytest.mark.parametrize("name", _generators())
def test_large_narrow_tables_answer_sampled_rows(name: str) -> None:
    """Past the arities every other sweep reaches, on 24 random rows a table."""
    cap, rng = LANGUAGES[name].backend.max_inputs, random.Random(name)
    for n, states, seed in _NARROW:
        if cap is not None and n > cap:
            continue
        table = narrow_automaton(n, states, seed)
        requests: list[tuple[dict[str, Any], int]] = [({}, 24)]
        if states == _WIDEST:
            requests += [({"width": 40}, 8), ({"balance": True}, 8)]
        for options, rows in requests:
            artifact = esolangs.generate(name, table, **options)
            for row in rng.sample(range(len(table)), rows):
                answer = artifact.evaluate(row_bits(row, n), limits=_LIMITS).answer
                assert answer == table[row], (name, n, states, seed, options, row)


def _ignoring(n: int, at: int, seed: str) -> str:
    """A random table over ``n`` inputs whose input ``at`` is ignored."""
    full = format(random.Random(seed).getrandbits(1 << n), f"0{1 << n}b")
    low = n - 1 - at
    return "".join(
        full[row >> (low + 1) << (low + 1) | row & ((1 << low) - 1)]
        for row in range(1 << n)
    )


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "wrong answers shipped only at n=12 with an ignored input in depots 2..7: "
    "Lorry's chunk digits (7bebb5a24, 179/4096 rows)"
)
@pytest.mark.parametrize("name", _generators())
def test_an_ignored_input_answers_sampled_rows(name: str) -> None:
    """Each input ignored in turn at 11 and 12 inputs, 24 random rows a table.

    The bug hit 2-6 of 48 rows and only inputs 1..6, so every position is
    checked; the whole registry takes about 13 minutes.
    """
    cap = LANGUAGES[name].backend.max_inputs
    for n in (11, 12):
        if cap is not None and n > cap:
            continue
        for at in range(n):
            table = _ignoring(n, at, f"{name}:{n}:{at}")
            artifact = esolangs.generate(name, table)
            rng = random.Random(f"{name}:{n}:{at}:rows")
            rows = rng.sample(range(len(table)), 24)
            _check_rows(artifact, table, n, rows, name, n, at)
