"""Every generator answers the checked rows of run-structured tables.

A size race ships its shortest candidate without running it, so a wrong
fold or prefix ships whenever it is shorter, and random tables rarely make
it shorter.  These tables do: see :func:`structured`.  A wrong candidate
has answered a whole span wrong, so rows beside each change and a few at
random catch it at a quarter of the cost of every row (slow interpreters
run 30-100 ms a row).
"""

import random
from collections.abc import Container
from typing import Any

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from tests.support.generator_support import (
    assert_cap_allowed,
    assert_proved_resource_cap,
)
from tests.support.reference import REFERENCE
from tests.support.witness_tables import (
    boundary_rows,
    narrow_automaton,
    on_inputs,
    row_bits,
    structured,
)

#: A step cap per row: a structured row runs far below it everywhere.
#: Each id checks every sixth structured table and every other ignored input:
#: rows of ~10^6 steps (~1.7 s native) took 2,350 s for all 1,767 structured
#: rows at n=10, against a weekly ceiling of 1,800 s and CI up to 2.5x slower.
_PARTS = 6


def _generators() -> list[str]:
    return sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def check_structured_rows(name: str, n: int, part: int = 0, parts: int = 1) -> int:
    """Return how many tables built; fail on the first wrong answer.

    Checks the tables whose index is ``part`` modulo ``parts``.
    """
    built = 0
    for i, table in enumerate(structured(n)):
        if i % parts != part:
            continue
        try:
            artifact = esolangs.generate(name, table)
        except esolangs.GeneratorCapError:
            assert_cap_allowed(name, n)
            continue
        built += 1
        rng = random.Random(f"{name}:{n}:{i}")
        for row in boundary_rows(table, rng):
            # The native runner: a step limit steps every row, ~1.8x slower.
            answer = artifact.evaluate(row_bits(row, n)).answer
            assert answer == table[row], (name, n, row, table)
    return built


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "wrong answers on run tables: Whitespace and CreativeScript v2 one-run "
    "fold (91f180836), APL ignored-input prefix (0af5dac0d)"
)
@pytest.mark.parametrize("part", list(range(_PARTS)))
@pytest.mark.parametrize("n", [8, 10])
@pytest.mark.parametrize("name", _generators())
def test_structured_tables_answer_the_checked_rows(
    name: str, n: int, part: int
) -> None:
    """Eight inputs, and ten, where CreativeScript v2's fold first broke."""
    cap = LANGUAGES[name].backend.max_inputs
    if (cap is None or n <= cap) and not check_structured_rows(name, n, part, _PARTS):
        # Nothing built: only a proved cap may refuse every table.
        assert_proved_resource_cap(name)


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
                answer = artifact.evaluate(row_bits(row, n)).answer
                assert answer == table[row], (name, n, states, seed, options, row)


def _ignoring(n: int, ignored: Container[int], seed: str) -> str:
    """A random table over ``n`` inputs, those in ``ignored`` changing nothing."""
    kept = tuple(at for at in range(n) if at not in ignored)
    size = 1 << len(kept)
    table = format(random.Random(seed).getrandbits(size), f"0{size}b")
    return on_inputs(table, kept, n)


def _check_ignoring(name: str, n: int, ignored: Container[int], seed: str) -> None:
    table = _ignoring(n, ignored, seed)
    artifact = esolangs.generate(name, table)
    for row in random.Random(f"{seed}:rows").sample(range(len(table)), 24):
        answer = artifact.evaluate(row_bits(row, n)).answer
        assert answer == table[row], (name, n, ignored, row)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "wrong answers shipped only at n=12 with an ignored input in depots 2..7: "
    "Lorry's chunk digits (7bebb5a24, 179/4096 rows)"
)
@pytest.mark.parametrize("half", [0, 1])
@pytest.mark.parametrize("n", [11, 12])
@pytest.mark.parametrize("name", _generators())
def test_an_ignored_input_answers_sampled_rows(name: str, n: int, half: int) -> None:
    """Each input ignored in turn at 11 and 12 inputs, 24 random rows a table.

    The bug hit 2-6 of 48 rows and only inputs 1..6, so every position is
    checked; the whole registry takes about 13 minutes.
    """
    cap = LANGUAGES[name].backend.max_inputs
    if cap is not None and n > cap:
        return
    for at in range(half, n, 2):
        _check_ignoring(name, n, (at,), f"{name}:{n}:{at}")


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "no table of 11 inputs or more ignored its first two: complementing every "
    "such one in brainfuck and Stisp passed all their tests"
)
@pytest.mark.parametrize("name", _generators())
def test_ignored_leading_inputs_answer_sampled_rows(name: str) -> None:
    """The first two to eleven inputs ignored, the reads a walk drops up front."""
    cap = LANGUAGES[name].backend.max_inputs
    for n, leading in ((11, 2), (12, 5), (13, 3), (14, 11)):
        if cap is None or n <= cap:
            _check_ignoring(name, n, range(leading), f"{name}:{n}:first {leading}")


def test_a_generator_wrong_past_two_leading_inputs_is_caught(monkeypatch) -> None:
    generate = esolangs.generate

    def wrong(name: str, table: str) -> object:
        half = len(table) // 2
        dropped = table[:half] == table[half:]
        return generate(name, table.translate({48: 49, 49: 48}) if dropped else table)

    monkeypatch.setattr(esolangs, "generate", wrong)
    with pytest.raises(AssertionError):
        test_ignored_leading_inputs_answer_sampled_rows(REFERENCE)
