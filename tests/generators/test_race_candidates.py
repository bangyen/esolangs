"""Every size-race candidate answers its tables when forced to ship.

A size race ships its shortest candidate unrun, so a candidate that rarely
wins is rarely executed: the Whitespace, CreativeScript v2 and APL wrong
answers all sat in one.  Each (call site, candidate) a request reaches is
forced to win on a spread of the tables that reach it, and the program it
shipped is run (every row to six inputs, then boundary rows).
"""

import random
from collections.abc import Iterator, Sequence
from itertools import product
from typing import Any

import pytest

import esolangs
from esolangs import GeneratorCapError
from esolangs.registry import LANGUAGES
from tests.support.race_force import Site, corpus, forced, hooked, race_outcomes, spread
from tests.support.witness_tables import (
    boundary_rows,
    narrow_automaton,
    row_bits,
    structured,
)

#: Length comparisons that are not a choice between two right programs.
_GUARDS = {
    ("languages/clockwise/generator.py", "_command_ring"),
    # A shorter hop between code cells of one fixed layout.  Refusing every hop
    # at n=11 grows the code into the tables, and _merge_code aborts.
    ("languages/malbolge/generator/emitter.py", "_Planner._route"),
    ("languages/nandypants/generator.py", "_chain_order"),
    # More weights than pools: the build declines, and forced past it aborts.
    ("languages/slow_acv_mammalian/generator.py", "_classed_toggles"),
    ("languages/stackflow/generator.py", "_stack_names"),
}

#: Races whose every candidate a cheaper test runs exhaustively, each named.
#: Forcing ``add``'s up to 126 forms and the reader's 4 through whole programs
#: took brainfuck and oBrainfuck past the 30-minute ceiling (2026-12-20).
_EXHAUSTED = {
    ("generation/raw_index.py", "add"): "tests/generators/test_raw_index.py",
    ("languages/brainfuck/generator.py", "_bits"): "tests/generators/test_raw_index.py",
}

#: Past the corpus: the sites it misses are forced at this arity.
_LARGE = 11
#: Tables, and rows of each, a race keyed by more than a length runs: COD's
#: outcomes at 40 tables of every boundary row pass five minutes, and 4 tables
#: of 12 rows miss its crash on narrow ones.
_KEYED = 12
_KEYED_ROWS = 4


def _generators() -> list[str]:
    return sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def _narrow(cap: int | None) -> list[str]:
    """Tables of few subtables a level, which no random table resembles."""
    return [
        narrow_automaton(n, states, seed)
        for n in range(7, min(cap or 9, 9) + 1)
        for states in (3, 4, 8)
        for seed in range(5)
    ]


def _requests(name: str) -> Iterator[tuple[dict[str, Any], list[str], int]]:
    """Each request's options, its tables, and how many to run per outcome."""
    cap = LANGUAGES[name].backend.max_inputs
    yield {}, corpus(cap), 40
    if narrow := _narrow(cap):
        yield {}, narrow, _KEYED
    if cap is None or cap >= _LARGE:
        yield {}, structured(_LARGE)[3::4], 4
    small = corpus(cap, 6)
    for options in ({"balance": True}, {"width": 6}, {"width": 40}):
        yield options, small, 6
    dialect = dict(esolangs.describe(name).dialect_settings)
    for values in product(*(entry["choices"] for entry in dialect.values())):
        if values != tuple(entry["default"] for entry in dialect.values()):
            chosen = dict(zip(dialect, values, strict=True))
            settings = esolangs.Language(name).settings(**chosen)
            yield {"settings": settings}, small, 6


def _wrong_row(
    name: str,
    table: str,
    options: dict[str, Any],
    rng: random.Random,
    most: int | None = None,
) -> int | None:
    n = len(table).bit_length() - 1
    artifact = esolangs.generate(name, table, **options)
    rows: Sequence[int] = range(len(table)) if n <= 6 else boundary_rows(table, rng)
    if most is not None and len(rows) > most:
        rows = rng.sample(rows, most)
    for row in rows:
        # No step limit: one routes every row through the stepping controller,
        # ~450x the native runner on brainfuck's table walk (~200k steps a row
        # at n = 6).  A candidate that never halts fails at the band's ceiling.
        if artifact.evaluate(row_bits(row, n)).answer != table[row]:
            return row
    return None


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "candidates that answer wrong: bit~ nested branch and Unsquare shared route "
    "(both shipped), EGL one-input constant half (92ced316d)"
)
@pytest.mark.parametrize("name", _generators())
def test_forced_race_candidates_answer(name: str) -> None:
    """Force each reached outcome; the shipped program answers every checked row."""
    rng = random.Random(name)
    small: set[Site] = set()
    with hooked() as races:
        for options, tables, per in _requests(name):

            def build(table: str, options: dict[str, Any] = options) -> object:
                return esolangs.generate(name, table, **options)

            outcomes = race_outcomes(races, build, tables, per)
            large = len(tables[0]) == 1 << _LARGE
            skipped = set(small) if large else set()
            small |= {site for site, _ in outcomes}
            for (site, index), reached in sorted(outcomes.items()):
                if site[:2] in _GUARDS or site[:2] in _EXHAUSTED or site in skipped:
                    continue
                keyed = site in races.keyed
                with forced(races, site, index):
                    for table in spread(reached, _KEYED) if keyed else reached:
                        races.clear()
                        rows = _KEYED_ROWS if keyed else None
                        row = _wrong_row(name, table, options, rng, rows)
                        assert row is None, (name, options, site, index, row, table)
                    assert races.fired, (name, options, site, index)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "COD's shared blocks crashed on narrow tables from n = 8 after 41,672 "
    "right rows of random ones (552b842a2)"
)
@pytest.mark.parametrize("name", _generators())
def test_narrow_tables_answer(name: str) -> None:
    rng = random.Random(name)
    for table in _narrow(LANGUAGES[name].backend.max_inputs):
        try:
            row = _wrong_row(name, table, {}, rng, 16)
        except GeneratorCapError:
            continue
        assert row is None, (name, row, table)
