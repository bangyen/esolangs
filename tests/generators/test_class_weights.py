"""Tables whose interchangeable inputs count by class answer in every read order."""

import random

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from tests.support.generator_support import assert_cap_allowed, shared_test_band
from tests.support.witness_tables import row_bits

# ``-`` is ignored.  The last input shares the heavier weight in the first, the
# first read is not the unit weight in either, and once an ``a`` is set the
# third table's ``b`` inputs change nothing.
_ORDERS = {
    "abba-ab": lambda a, b: "0100101101110"[3 * a + b],
    "aabbaabb": lambda a, b: "0001011001101100111010011"[5 * a + b],
    "abbab": lambda a, b: str(b & 1 if a == 0 else a - 1),
}
_LANGUAGES = sorted(name for name, lang in LANGUAGES.items() if lang.backend)


def _banded(test: str) -> list[object]:
    """Every generator, in the band its ``[test_bands]`` gives ``test``."""
    return [
        pytest.param(name, marks=getattr(pytest.mark, band))
        if (band := shared_test_band(name, test))
        else name
        for name in _LANGUAGES
    ]


def _generate(language: str, table: str, n: int) -> esolangs.Program | None:
    """The program for ``table``, or None where a cap allows a refusal."""
    try:
        return esolangs.generate(language, table)
    except esolangs.GeneratorCapError:
        assert_cap_allowed(language, n)
        return None


def _ones(row: str, order: str, name: str) -> int:
    return sum(bit == "1" for bit, c in zip(row, order, strict=True) if c == name)


@pytest.mark.parametrize(
    "language", _banded("classes_count_whatever_order_they_are_read_in")
)
def test_classes_count_whatever_order_they_are_read_in(language: str) -> None:
    for order, output in _ORDERS.items():
        n = len(order)
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        table = "".join(
            output(*(_ones(row, order, name) for name in "ab")) for row in rows
        )
        artifact = _generate(language, table, n)
        if artifact is None:
            continue
        for row in {0, (1 << n) - 1, *random.Random(n).sample(range(1 << n), 14)}:
            bits = [int(bit) for bit in rows[row]]
            assert artifact.evaluate(bits).answer == table[row], (order, rows[row])


# A minus sign counts down: a comparison, one with its places interleaved and
# an ignored input, and a balance whose first and last inputs count down.
_SIGNED = {
    (8, 4, 2, 1, -8, -4, -2, -1): lambda total: total < 0,
    (-4, 4, 0, 2, -2, -1, 1): lambda total: total > 0,
    (-1, 1, 1, -1, 1, -1, 1, -1): lambda total: total in (-1, 0, 3),
}


@pytest.mark.medium
@pytest.mark.parametrize("language", _banded("signed_sums_answer_every_way_round"))
def test_signed_sums_answer_every_way_round(language: str) -> None:
    for weights, output in _SIGNED.items():
        n = len(weights)
        rows = [row_bits(row, n) for row in range(1 << n)]
        table = "".join(
            str(int(output(sum(w * x for w, x in zip(weights, bits, strict=True)))))
            for bits in rows
        )
        artifact = _generate(language, table, n)
        if artifact is None:
            continue
        for row in {0, (1 << n) - 1, *random.Random(n).sample(range(1 << n), 14)}:
            assert artifact.evaluate(rows[row]).answer == table[row], (weights, row)
