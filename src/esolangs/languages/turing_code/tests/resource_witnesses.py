"""Block alphabets attaining the packed source-size bound."""

import itertools
import random

from esolangs.languages.turing_code.generator import _reversed_order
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


def _wide_pairs(m: int) -> str:
    """Construct tapes with long codes and many distinct blocks at competing depths."""
    wide = [(8 + i, 8 + (i + shift) % 8) for shift in range(8) for i in range(8)]
    pairs = [(i, i + 1) for i in range(0, 8, 2)] + wide
    count = 1 << (m - 3)
    if m == 12:
        pairs.append((0, 8))
        pairs.extend(itertools.islice(itertools.cycle(wide[4:]), count - len(pairs)))
    elif m == 13:
        pairs[12:12] = [(i // 8, 8 + i % 8) for i in range(31)]
        # Code 100 is the only three-digit tape code. Pair it both ways
        # with cheaper codes so that packing once more costs extra rules.
        top = wide[-1]
        pairs.append(top)
        for other in wide[8:-1]:
            pairs.extend((other, top, top, other))
        pairs.extend([top] * (count - len(pairs)))
    elif m == 14:
        mixed = [(i // 8, 8 + i % 8) for i in range(64)]
        mixed.extend((8 + i % 8, i // 8) for i in range(36))
        pairs[12:12] = mixed
        wide = wide[8:]
        for j in range(count - len(pairs)):
            shift = (j % 2) * (1 + j // (2 * len(wide)))
            pairs.append(wide[(j // 2 + shift) % len(wide)])
    else:
        pairs = [(i, j) for i in range(16) for j in range(16) if min(i, j) < 8]
        pairs.extend(wide)
        # At 15 keep both masks wide. From 16 every three-digit
        # pair is available. Cycle offsets twice to inhibit deeper packing.
        alphabet = wide if m == 15 else pairs[98:]
        size = len(alphabet)
        square = size**2
        for j in range((count - len(pairs)) // 4):
            for code in (j % square, (j + 1 + j // square) % square):
                offset, index = divmod(code, size)
                pairs.extend((alphabet[index], alphabet[(index + offset) % size]))
    masks = [mask for pair in pairs for mask in pair]
    order = _reversed_order(m - 2)
    return "".join(str(masks[pos] >> bit & 1) for bit in range(4) for pos in order)


def resource_tables(n: int) -> tuple[str, ...]:
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    _, m = size_and_inputs(n)
    tables = [parity, _balanced(m) * (1 << (n - m))]
    if 12 <= m <= 22:
        tables.append(_wide_pairs(m) * (1 << (n - m)))
    elif full_depth(m) >= 2:
        tables.append(_skewed(m) * (1 << (n - m)))
    return tuple(tables)
