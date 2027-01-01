"""Flipping one row of a table flips that row's answer, and no other.

T is a seeded table, non-constant with every input essential; T' is T with
row r flipped.  Both are generated back to back in one process, so state a
generator carries between calls (a cache keyed by n or by shape, a module
global) shows, as do a table-independent program and a row-order slip at an
asymmetric row: P(T) and P(T') differ, P(T) answers T[r], P(T') answers
T'[r] and, on r's neighbour s = r ^ 1, T[s].  A generator whose table is
capped below n falls back to a Hamming-1 pair of tables it does generate.
"""

import itertools
import random

import pytest

import esolangs
from esolangs.exceptions import GeneratorCapError
from esolangs.registry import LANGUAGES
from tests.support.evaluation import _row_answerer

GENERATORS = sorted(name for name, lang in LANGUAGES.items() if lang.backend)

#: Seconds a row's answer may take (termination mode settles by a cycle).
_BOUND = 5.0


def _table(n: int, seed: int) -> str:
    """A seeded table that is non-constant and reads every input."""
    rng = random.Random(seed)
    while True:
        table = "".join(rng.choice("01") for _ in range(1 << n))
        if 0 < table.count("1") < len(table) and all(
            any(table[r] != table[r ^ (1 << i)] for r in range(len(table)))
            for i in range(n)
        ):
            return table


def _flipped(table: str, row: int) -> str:
    return table[:row] + "10"[int(table[row])] + table[row + 1 :]


def _generates(name: str, table: str) -> bool:
    try:
        esolangs.generate(name, table)
    except GeneratorCapError:
        return False
    return True


def flip_witness(name: str, n: int) -> tuple[str, int]:
    """``(table, row)``: seeded at ``n``, else a Hamming-1 pair that generates."""
    table, row = _table(n, 1847 + n), random.Random(1848 + n).randrange(1 << n)
    if _generates(name, table) and _generates(name, _flipped(table, row)):
        return table, row
    for m in (1, 2):
        for bits in itertools.product("01", repeat=1 << m):
            table = "".join(bits)
            if len(set(table)) < 2:
                continue
            for row in range(1 << m):
                if _generates(name, table) and _generates(name, _flipped(table, row)):
                    return table, row
    pytest.fail(f"{name}: no Hamming-1 pair of tables generates")


def _answerer(name: str):
    answer = _row_answerer(
        name,
        terminating=LANGUAGES[name].contract.answer_mode == "termination",
        isolated=False,
        scale=None,
        max_output=None,
        max_memory=None,
    )

    def at(program, row: int, n: int) -> str:
        bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
        if isinstance(program, esolangs.TemplateArtifact):
            source, stdin = esolangs.Language(name).instantiate(program, bits), ""
        else:
            source, stdin = program, esolangs.encode_inputs(name, bits)
        return answer(source, stdin, _BOUND)

    return at


def check_flip(name: str, n: int, generate=esolangs.generate) -> None:
    table, row = flip_witness(name, n)
    n = (len(table) - 1).bit_length()
    other = _flipped(table, row)
    first, second = generate(name, table), generate(name, other)
    assert first.source != second.source, "the program ignores its table"
    at = _answerer(name)
    got = (at(first, row, n), at(second, row, n), at(second, row ^ 1, n))
    assert got == (table[row], other[row], table[row ^ 1]), (table, row, got)


def _cases():
    """n=3 and n=6, since routes switch with n.  The n=6 cases are medium:
    measured 2026-12-31 in one process, every generator's took under 0.5 s
    but one's 2.7 s, over the fast band."""
    for name in GENERATORS:
        yield pytest.param(name, 3, id=f"{name}-3")
        yield pytest.param(name, 6, id=f"{name}-6", marks=[pytest.mark.medium])


@pytest.mark.parametrize(("name", "n"), list(_cases()))
def test_flipping_one_row_flips_only_that_answer(name: str, n: int) -> None:
    check_flip(name, n)


def _cached_by_arity(generate):
    cache: dict[int, object] = {}

    def cached(name, table, **options):
        return cache.setdefault(len(table), generate(name, table, **options))

    return cached


@pytest.mark.parametrize(
    "fault",
    [
        # Ignores its table: every table gets one fixed table's program.
        lambda generate: (
            lambda name, table, **o: generate(name, "0" * (len(table) - 1) + "1", **o)
        ),
        # Reads its rows in reverse order.
        lambda generate: lambda name, table, **o: generate(name, table[::-1], **o),
        # Keeps the first program it made for each input count.
        _cached_by_arity,
    ],
    ids=["ignores-table", "reversed-rows", "cached-by-arity"],
)
def test_a_faulty_generator_is_caught(fault) -> None:
    """Positive controls, on brainfuck."""
    with pytest.raises(AssertionError):
        check_flip("brainfuck", 3, generate=fault(esolangs.generate))
