"""Area admission for forward residual joins."""

from __future__ import annotations

import random

import pytest

import esolangs
from esolangs.languages.line.generator.layout import _has_goto
from esolangs.languages.line.tests.test_boolean_line_projection import _execute
from tests.support.witness_tables import parity


def _majority(n: int) -> str:
    """The ``n``-input majority table."""
    return "".join("1" if row.bit_count() > n // 2 else "0" for row in range(1 << n))


def _sample(n: int, count: int, seed: int) -> list[str]:
    rng = random.Random(seed)
    return ["".join(rng.choice("01") for _ in range(1 << n)) for _ in range(count)]


class TestLineReturnScope:
    """Forward joins admit the structured tables."""

    def test_forward_joins_admit_parity_beyond_ancestor_return_scope(self) -> None:
        """Streaming stems win parity at n=7, 8 and majority from n=8.

        Packed trees beat them on parity at n=5, 6 (513,750 against 996,800
        pixels at 5) and on majority at n=6, 7 (2,067,738 against 3,404,000
        at 7).
        """
        for build, wins in ((parity, {7, 8}), (_majority, {8})):
            for n in range(5, 9):
                payload = esolangs.generate("Line", build(n)).source._payload
                assert _has_goto(payload) == (n in wins), (build.__name__, n)

    @pytest.mark.medium
    @pytest.mark.parametrize("start", [0, 100])
    @pytest.mark.parametrize(
        ("n", "shared_counts"),
        [
            (5, (0, 0, 0, 0)),
            pytest.param(6, (0, 0, 0, 0), marks=pytest.mark.slow),
            pytest.param(7, (0, 0, 0, 0), marks=pytest.mark.slow),
            (8, (0, 0, 0, 0)),
        ],
    )
    def test_random_tables_rarely_admit_shared_layouts(
        self,
        n: int,
        start: int,
        shared_counts: tuple[int, ...],
    ) -> None:
        """The seeded tables keep the shorter inline layout after run packing."""
        tables = _sample(n, 200, seed=11 + n)[start : start + 50]
        gotos = 0
        for table in tables:
            generated = esolangs.generate("Line", table).source
            if _has_goto(generated._payload):
                _execute(table, generated, range(1 << n))
                gotos += 1
        assert gotos == shared_counts[start // 50]
