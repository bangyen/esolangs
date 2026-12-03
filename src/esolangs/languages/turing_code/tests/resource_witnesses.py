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


def _wide_mask_pairs(m: int) -> str:
    """Spend the narrow mask occurrences on distinct sixteen-row blocks."""
    wide = [(8 + i, 8 + (i + shift) % 8) for shift in range(8) for i in range(8)]
    masks = [(i, j) for i in range(16) for j in range(16) if min(i, j) < 8] + wide
    if m == 23:
        pairs = [(i, i + 1) for i in range(0, 98, 2)]
        wide_pairs = [
            (98 + i, 98 + (i + shift) % 158) for shift in range(158) for i in range(158)
        ]
        pairs.extend(wide_pairs[:158])
        pairs.extend((8 + i // 158, 98 + i % 158) for i in range(8327))
        pairs.extend(wide_pairs[158:])
        repeat = pairs[9998:]
    else:
        pairs = [(i, i + 1) for i in range(0, 256, 2)]
        initial = set(pairs)
        unused = (
            pair
            for pair in itertools.product(range(256), repeat=2)
            if pair not in initial
        )
        cheapest = sorted(
            unused, key=lambda pair: sum((i < 98) + (i < 8) for i in pair)
        )
        chosen = cheapest[: 64751 - len(pairs)]
        pairs.extend(pair for pair in chosen if min(pair) < 98)
        pairs.extend(pair for pair in chosen if min(pair) >= 98)
        repeat = pairs[-20000:]
        pairs.append(repeat[0])
    count = 1 << (m - 4)
    for j in range((count - len(pairs)) // 2):
        pairs.extend(
            (repeat[j % len(repeat)], repeat[(j + 1 + j // len(repeat)) % len(repeat)])
        )
    blocks = bytearray(v for pair in pairs for i in pair for v in masks[i])
    order = _reversed_order(m - 2)
    return bytes(
        48 + (blocks[i] >> bit & 1) for bit in range(4) for i in order
    ).decode()


def _four_level_tape(m: int) -> str:
    """Use every sixteen-row block, then distinct pairs of the longest codes."""
    first = [(i, i + 1) for i in range(0, 256, 2)]
    initial = set(first)
    late = []
    for i, j in itertools.product(range(256), repeat=2):
        if (i, j) not in initial:
            (late if min(i, j) >= 8 and max(i, j) >= 98 else first).append((i, j))
    words = []
    for a, b in itertools.chain(first, late):
        masks = (*divmod(a, 16), *divmod(b, 16))
        words.append(
            bytes(
                48 + (masks[index] >> bit & 1)
                for bit in range(4)
                for index in (0, 2, 1, 3)
            )
        )

    length = len(late)
    available, start = _repeat_alphabet(m, 4, length)
    tape = [
        _offset_rank(pos, len(words), length, available, start)
        for pos in range(1 << (m - 4))
    ]
    arranged = [words[tape[i]] for i in _reversed_order(m - 4)]
    return b"".join(bytes(word[j] for word in arranged) for j in range(16)).decode()


def _ranked_pair(rank: int, bands: tuple[int, ...]) -> tuple[int, int]:
    """Unrank diagonals first, then rectangles in order of their cheaper child."""
    size = sum(bands)
    if rank < size:
        return rank, rank
    rank -= size
    starts = tuple(itertools.accumulate((0, *bands)))
    for low, left in enumerate(bands):
        for high in range(low, len(bands)):
            right = bands[high]
            if low == high:
                count = left * (left - 1)
                if rank < count:
                    offset, index = divmod(rank, left)
                    return starts[low] + index, starts[low] + (
                        index + offset + 1
                    ) % left
            else:
                count = 2 * left * right
                if rank < count:
                    order, slot = divmod(rank, left * right)
                    i, j = divmod(slot, right)
                    pair = starts[low] + i, starts[high] + j
                    return pair[::-1] if order else pair
            rank -= count
    raise IndexError(rank)


def _repeat_alphabet(m: int, depth: int, late: int) -> tuple[int, int]:
    """Cap distinct pairs so the following packing depth ends the race."""
    available = late * (late - 2) // 2 * 2
    prefix = 1 << (1 << depth)
    if full_depth(m) > depth:
        cells = 1 << (m - depth - 1)
        available = min(available, cells // (8 if depth == 4 else 16))
    widest = len(str(prefix // 2 + available + 1))
    start = max(available // 2, 10 ** (widest - 1) - 2 - prefix // 2)
    return available, start


def _offset_rank(
    pos: int, prefix: int, late: int, available: int, repeat_start: int
) -> int:
    """Return one tape rank without materializing its complete dictionary."""
    if pos < prefix:
        return pos
    rank, side = divmod(pos - prefix, 2)
    if rank >= available:
        j, outer_side = divmod(rank - available, 2)
        width = available - repeat_start
        rank = repeat_start + (j + outer_side * (2 + j // width)) % width
    offset, index = divmod(rank, late)
    return prefix - late + (index + side * (2 + offset)) % late


def _six_level_pair(rank: int) -> tuple[int, int]:
    """Unrank the 76-input dictionary, spending one digit per extra mixed pair."""
    narrow = 10**9 - 2
    wide = 2**32 - narrow
    mixed = 2312886882819499498
    if rank < narrow // 2:
        return 2 * rank, 2 * rank + 1
    rank -= narrow // 2
    if rank < wide:
        return narrow + rank, narrow + rank
    rank -= wide
    if rank < mixed:
        i, j = divmod(rank, wide)
        return 10**8 - 2 + i, narrow + j
    shift, index = divmod(rank - mixed, wide)
    return narrow + index, narrow + (index + shift + 1) % wide


def _transition_rank(pos: int) -> int:
    """Depth-five tape rank at the depth-six price crossing."""
    count = 13169696378208920301
    rank, side = divmod(pos, 2)
    if rank >= count:
        # Pair the last prefix symbol with the first repeat to align the
        # offset cycle. The wrap has offset one within the repeat alphabet.
        start = 10**19
        tail = rank - count
        rank = start
        if tail:
            j, outer_side = divmod(tail - 1, 2)
            width = count - start
            rank += (j + outer_side * (2 + j // width)) % width
    return _six_level_pair(rank)[side]


def _four_level_word(rank: int) -> bytes:
    a, b = _ranked_pair(rank, (8, 248))
    masks = (*divmod(a, 16), *divmod(b, 16))
    return bytes(48 + (masks[i] >> bit & 1) for bit in range(4) for i in (0, 2, 1, 3))


def _five_level_word(m: int, pos: int) -> bytes:
    """Return the 32 high-input bits at a bit-reversed tape position."""
    wide = 65536 - 9998
    if m == 76:
        children = _ranked_pair(_transition_rank(pos), (7950, 2048, wide))
    else:
        late = wide * (wide - 1) + 2 * 1024 * wide
        available, start = _repeat_alphabet(m, 5, late)
        rank = _offset_rank(pos, 2**32, late, available, start)
        children = _ranked_pair(rank, (8974, 1024, wide))
    words = tuple(map(_four_level_word, children))
    return bytes(itertools.chain.from_iterable(zip(*words, strict=True)))


def resource_tables(n: int) -> tuple[str, ...]:
    if 43 <= n <= 76:
        order = _reversed_order(n - 5)
        words = [_five_level_word(n, pos) for pos in order]
        return (b"".join(bytes(word[j] for word in words) for j in range(32)).decode(),)
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    _, m = size_and_inputs(n)
    tables = [parity, _balanced(m) * (1 << (n - m))]
    if 12 <= m <= 22:
        tables.append(_wide_pairs(m) * (1 << (n - m)))
    elif m in (23, 24):
        tables.append(_wide_mask_pairs(m) * (1 << (n - m)))
    elif 25 <= m <= 42:
        tables.append(_four_level_tape(m) * (1 << (n - m)))
    elif full_depth(m) >= 2:
        tables.append(_skewed(m) * (1 << (n - m)))
    return tuple(tables)
