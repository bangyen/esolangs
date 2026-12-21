"""Check the two packed source maxima across the finite and numbered-block regimes."""

from decimal import Decimal

import pytest

from esolangs.generation.bit_lookup import bit_lookup
from esolangs.generation.packed_decoder import _chunk_shift
from esolangs.generation.projection import essential_inputs
from tests.proofs._packed_subtract import (
    bit_chars,
    block_width,
    forced_ones,
    packed_chars,
)
from tests.proofs._witness_builders import _sbleq_worst


def _finite_tree_floor(table: str) -> int:
    """Charge surviving 16..256-row tests and their distinct explicit targets."""
    octets = bytes(int(table[i : i + 8], 2) for i in range(0, len(table), 8))
    tests = 0
    targets = [0, 0]
    for width in (2, 4, 8, 16, 32):
        words = {octets[i : i + width] for i in range(0, len(octets), width)}
        half = width // 2
        split = [(w[:half], w[half:]) for w in words if w[:half] != w[half:]]
        tests += len(split)
        for side in (0, 1):
            children = {int.from_bytes(pair[side], "big") for pair in split}
            cut = 1 << (2 * width)
            targets[side] += sum(word // cut != word % cut for word in children)
    count = min(targets)
    return 6 * tests - 1 + sum(count - 10**j for j in range(1, len(str(count))))


@pytest.mark.medium
def test_finite_packed_witnesses() -> None:
    for n in range(13, 25):
        table = _sbleq_worst(n)
        assert len(essential_inputs(table, n)) == n
        k = _chunk_shift(n)
        p = 1 << k
        low = 10 ** (len(str((1 << p) - 1)) - 1)
        assert all(int(table[i : i + p], 2) >= low for i in range(0, len(table), p))
        assert _finite_tree_floor(table) >= max(
            packed_chars(n, direct=d) for d in (True, False)
        )


def _numbered_tree_floor(n: int) -> int:
    width = block_width(n)
    blocks = (1 << n) // width
    assert blocks >= 128
    middle = 30 * (blocks // 32)
    bits = ((blocks - 1).bit_length() + 3) // 4
    relays_missed = n * (1 << (2 * bits))
    charged = 3 * middle - 30 - relays_missed
    return charged * (5 + len(str(blocks // 32 - 2))) - 1


def test_numbered_block_inequalities() -> None:
    for n in (16, *range(25, 36), 64, 128, 255):
        assert _numbered_tree_floor(n) >= max(
            packed_chars(n, direct=d) for d in (True, False)
        )
    assert all(32 * forced_ones(n) <= n for n in (256, 512, 1024, 2048, 4095))
    # 256 <= n < 4096 packs a power of two from 256 to 16,384 rows a chunk,
    # and the forced run depends on that width alone: 32 * 5 <= 256.
    for shift in range(8, 15):
        width = 1 << shift
        size = 1 << width
        spare = size - 10 ** Decimal(size).adjusted()
        assert width + 1 - spare.bit_length() <= 5


def test_projected_bit_lookup_dominates_small_packed_headers() -> None:
    for direct, cutoff in ((True, 9), (False, 10)):
        for n in range(1, cutoff + 1):
            ms = (
                range(1, n + 1)
                if n <= 4
                else tuple(m for m in (1, 2, 3, 4, 8, n) if m <= n)
            )
            for m in ms:
                k = _chunk_shift(m)
                p = 1 << k
                full = 1 << (m - k)
                # Every ignored read enlarges the packed header. Zero literals
                # save exactly the maximum digit count per chunk (sign included).
                packed_floor = packed_chars(m, direct=direct) - full * len(
                    str((1 << p) - 1)
                )
                weights = (0,) * (n - m) + tuple(1 << i for i in reversed(range(m)))
                size = len(bit_lookup(weights, "0" * (1 << m), direct=direct))
                assert size < packed_floor
                assert size <= bit_chars(n, direct=direct)
        for n in (cutoff + 1, 16, 32, 64, 128, 255):
            raw = bit_chars(n, direct=direct) if n == 10 else 2 * (1 << n)
            assert raw > packed_chars(n, direct=direct)
