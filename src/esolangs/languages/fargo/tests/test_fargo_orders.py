"""Fargo's expression splits on its inputs in the best of four named orders."""

from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.decision import folding_orders
from esolangs.generation.projection import SignedSum
from esolangs.languages.fargo import generator
from esolangs.languages.fargo.generator import _counted_program
from tests.support.execution import run_observed as run

#: Rules of two halves a and b of six inputs, and their sizes.
_RULES: dict[str, tuple[Callable[[int, int], bool], int]] = {
    "a < b": (lambda a, b: a < b, 180),
    "a == b": (lambda a, b: a == b, 162),
    "carry": (lambda a, b: a + b >= 64, 174),
    "top sum bit": (lambda a, b: (a + b) >> 5 & 1 == 1, 158),
}


def _halves(rule: Callable[[int, int], bool], k: int) -> str:
    size = 1 << k
    return "".join("01"[rule(a, b)] for a in range(size) for b in range(size))


def test_two_numbers_are_read_in_step(monkeypatch: pytest.MonkeyPatch) -> None:
    # The state walk is shorter on some of these; this pins the order race.
    monkeypatch.setattr(generator, "_walk", lambda *_: [])
    for name, (rule, size) in _RULES.items():
        table = _halves(rule, 6)
        artifact = esolangs.generate("Fargo", table)
        assert len(artifact.source) == size, name
        # 37 and 64 are coprime: every 37th row meets each b.
        for row in range(0, len(table), 37):
            bits = [row >> (11 - i) & 1 for i in range(12)]
            assert artifact.evaluate(bits).answer == table[row], (name, row)


def test_an_order_must_fold_a_tenth_more() -> None:
    assert len(folding_orders(_halves(lambda a, b: a < b, 4))) > 1
    # Parity's diagram is the same in every order.
    parity = "".join("01"[row.bit_count() & 1] for row in range(256))
    assert folding_orders(parity) == [list(range(8))]


def test_nine_weights_keep_their_parameters() -> None:
    """The ninth function was named ``i``, its own parameter, and did not run."""
    weights = tuple(range(1, 10))
    counts = "".join("01"[count % 3 == 0] for count in range(sum(weights) + 1))
    program = _counted_program(SignedSum(weights, 0, counts))
    assert program is not None
    for row in range(0, 1 << 9, 7):
        bits = f"{row:09b}"
        count = sum(w for w, bit in zip(weights, bits, strict=True) if bit == "1")
        assert run("Fargo", program, stdin=f"{row}\n").output == counts[count]
