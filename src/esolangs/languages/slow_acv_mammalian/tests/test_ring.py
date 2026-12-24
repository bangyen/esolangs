"""The ring: array 0's sum modulo the I/O modulus, an input of any weight."""

import random

import pytest

from esolangs.generation.projection import WeightedLookup, input_weights
from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _lookup(weights: tuple[int, ...], seed: int) -> WeightedLookup:
    rng = random.Random(seed)
    size = sum(map(abs, weights)) + 1
    return WeightedLookup(weights, "".join(rng.choice("01") for _ in range(size)))


def _check(source: str, lookup: WeightedLookup, rows: list[int], **dialect) -> None:
    n = len(lookup.weights)
    least = -sum(weight for weight in lookup.weights if weight < 0)
    for row in rows:
        bits = f"{row:0{n}b}"
        at = least + sum(
            weight
            for weight, bit in zip(lookup.weights, bits, strict=True)
            if bit > "0"
        )
        io = ScriptedIO(bits)
        run(source, io, **dialect)
        assert io.getvalue() == lookup.table[at]
        assert io.reads == n


def test_doublings_turn_through_every_weight() -> None:
    """Weights rise, fall and change sign; zeros are popped or read late."""
    for weights in (
        (1, 2, 4, 8),
        (-4, -2, -1, 4, 2, 1),
        (1, -128, 2),
        (0, 0, 2, 0, -1, 1, 0),
        (-1,),
    ):
        lookup = _lookup(weights, 1847)
        for resume in ("at", "after"):
            source = boolean._ringed(lookup, 255, resume)
            assert source is not None
            rows = list(range(1 << len(weights)))
            _check(source, lookup, rows, leapfrog_resume=resume)


def test_io_256_only_shifts() -> None:
    """Without the turn, weights fall to one; any other order is declined."""
    falling = _lookup((-4, 2, 2, -1, 1), 7)
    for resume in ("at", "after"):
        source = boolean._ringed(falling, 256, resume)
        assert source is not None
        _check(source, falling, list(range(32)), io_modulus=256, leapfrog_resume=resume)
        assert boolean._ringed(_lookup((1, 2), 7), 256, resume) is None


def test_an_odd_factor_adds_the_input_so_many_times() -> None:
    """Odd weights and their doubles, of either sign, ignored inputs among them."""
    for weights in (
        (3,),
        (-5, 3),
        (1, 1, 3, 3),
        (6, -7, 0, 0, 12, -1),
        (0, 9, 0, 5, 40, 0, 0),
        (11, 13, -15, 17, 19, -21),
    ):
        lookup = _lookup(weights, 1847)
        for resume in ("at", "after"):
            source = boolean._ringed(lookup, 255, resume)
            assert source is not None
            rows = list(range(1 << len(weights)))
            _check(source, lookup, rows, leapfrog_resume=resume)
    falling = _lookup((-12, 3, 5, 0, -7), 7)
    source = boolean._ringed(falling, 256, "after")
    assert source is not None
    _check(source, falling, list(range(32)), io_modulus=256)


def test_what_the_ring_cannot_index_is_declined() -> None:
    """More sums than residues."""
    assert boolean._ringed(_lookup((128, 64, 32, 16, 8, 4, 2, 1), 7), 255, "at") is None


def test_classes_are_respelled_in_powers_of_two() -> None:
    """Counts of 0..2 and 0..1 index by 1 and 3; the ring takes 1 and 4."""
    respelled = boolean._binary_classes(WeightedLookup((1, 3, 1), "011010"))
    assert respelled == WeightedLookup((1, 4, 1), "0110010")
    signed = WeightedLookup((1, -2, 2), "011010")
    assert boolean._binary_classes(signed) is signed


@pytest.mark.medium
def test_a_comparison_of_two_numbers_ships_the_ring() -> None:
    """``a < b`` on 12 inputs needs 127 sums: 84,664 characters before."""
    table = "".join(str(int(row >> 6 < row & 63)) for row in range(1 << 12))
    source = boolean.slow_acv_mammalian(table)
    assert len(source) == 5148
    for row in random.Random(1847).sample(range(1 << 12), 24):
        io = ScriptedIO(f"{row:012b}")
        run(source, io)
        assert io.getvalue() == table[row]
        assert io.reads == 12


@pytest.mark.medium
def test_seven_unlike_inputs_ship_the_ring() -> None:
    """A random table's 128 rows are 128 sums."""
    rng = random.Random(1847)
    table = "".join(rng.choice("01") for _ in range(128))
    source = boolean.slow_acv_mammalian(table)
    assert source == boolean._ringed(input_weights(table, 7), 255, "after")
    _check(source, input_weights(table, 7), list(range(128)))
