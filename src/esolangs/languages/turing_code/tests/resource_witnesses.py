"""Block alphabets attaining the packed source-size bound."""

import itertools
import random

from esolangs.languages.turing_code.proof_formulas import (
    _packed_cost,
    full_depth,
    size_and_inputs,
)


def _block(top: int, bottom: int, half: int) -> int:
    """Interleave the two outermost inputs as row and column of four quarters."""
    block = 0
    for high, value in enumerate((top, bottom)):
        for j in range(half):
            block |= (value >> j & 1) << (2 * (high * half + j))
            block |= (value >> (j + half) & 1) << (2 * (high * half + j) + 1)
    return block


def _balanced(m: int) -> str:
    if m <= 2:
        return ("01", "0110")[m - 1]
    depth = full_depth(m)
    bits = 1 << depth
    half = bits // 2
    mask = (1 << half) - 1
    # In the four quarters [X,Y;Y,X], take every even-parity (X,Y).
    # Flipping a bit in the last quarter makes both row halves and both
    # column halves collectively run through the entire alphabet.
    basis = []
    for j in range(1, bits):
        pair = (1 << j) | 1
        swapped = ((pair & mask) << half) | (pair >> half)
        basis.append(_block(pair, swapped, half))
    # Each independent even-weight translation preserves both balances.
    # The final direction changes the top parity; all earlier ones do not.
    basis.extend(_block(0, (1 << j) | 1, half) for j in range(1, bits))
    basis.append(_block(1, 1, half))
    blocks = [_block(0, 1 << half, half)]
    for direction in basis[: m - depth - 1]:
        blocks.extend([word ^ direction for word in blocks])
    return "".join(str((word >> j) & 1) for j in range(2 * bits) for word in blocks)


def _skewed(m: int) -> str:
    """Every depth-d block once, then random blocks holding the widest codes.

    d is the cheapest depth, at least 2, where top codes start to differ in
    width.  Random fill keeps the next level's pairs distinct, so deeper
    packing does not pay; every seed tried (10 each at n = 10, 11, 16)
    attains the bound.
    """
    depth = max(2, min(range(full_depth(m) + 1), key=lambda d: _packed_cost(m, d)))
    rng = random.Random(m)
    size, stride = 1 << depth, 1 << (m - depth)
    blocks = list(itertools.product((0, 1), repeat=size))
    rng.shuffle(blocks)
    widest = len(str(1 + len(blocks)))
    wide = [b for i, b in enumerate(blocks) if len(str(2 + i)) == widest]
    rows = [0] * (1 << m)
    for pos in range(stride):
        block = blocks[pos] if pos < len(blocks) else rng.choice(wide)
        # Tape position pos holds the block at the bit-reversed index.
        i = int(format(pos, f"0{m - depth}b")[::-1], 2)
        for j in range(size):
            rows[i + j * stride] = block[j]
    return "".join(map(str, rows))


def resource_tables(n: int) -> tuple[str, ...]:
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    _, m = size_and_inputs(n)
    tables = [parity, _balanced(m) * (1 << (n - m))]
    if full_depth(m) >= 2:
        tables.append(_skewed(m) * (1 << (n - m)))
    return tuple(tables)
