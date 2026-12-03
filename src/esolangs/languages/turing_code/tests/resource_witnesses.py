"""Block alphabets attaining the packed source-size bound."""

import itertools
import random
from collections.abc import Callable
from functools import partial

from esolangs.languages.turing_code.generator import _reversed_order
from esolangs.languages.turing_code.proof_formulas import (
    _digits,
    _packed_cost,
    _pair_peak,
    _uniform_suffix,
    full_depth,
    packing_plan,
    size_and_inputs,
    three_depth_plan,
    transition_plan,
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


def _transition_pair(
    rank: int, narrow: int, wide: int, count: int, *, descending: bool = False
) -> tuple[int, int]:
    """Introduce every code, then spend the fewest digits on new distinct pairs."""
    if rank < narrow // 2:
        return 2 * rank, 2 * rank + 1
    rank -= narrow // 2
    if rank < wide:
        return narrow + rank, narrow + rank
    rank -= wide
    extra = count - wide**2 - narrow // 2
    first_medium = max(0, (narrow + 2) // 10 - 2)
    medium = narrow - first_medium
    for flipped in (False, True):
        mixed = min(extra, medium * wide)
        if rank < mixed:
            i, j = divmod(rank, wide)
            pair = (narrow - 1 - i if descending else first_medium + i), narrow + j
            return pair[::-1] if flipped else pair
        rank -= mixed
        extra -= mixed
    if rank < extra:
        shift, index = divmod(rank, medium)
        return first_medium + index, first_medium + (index + shift + 2) % medium
    shift, index = divmod(rank - extra, wide)
    return narrow + index, narrow + (index + shift + 1) % wide


def _transition_rank(pos: int, alphabet: int, count: int) -> int:
    """Repeat the widest wide-wide pairs after the price crossing."""
    narrow = 10 ** (len(str(alphabet + 1)) - 1) - 2
    wide = alphabet - narrow
    rank, side = divmod(pos, 2)
    if rank >= count:
        start = max(10 ** (len(str(count + 1)) - 1), count - wide * (wide - 1))
        # An odd prefix ends with a wrap before the offset-two cycle.
        tail = rank - count - count % 2
        rank = start
        if tail >= 0:
            j, outer_side = divmod(tail, 2)
            width = count - start
            rank += (j + outer_side * (2 + j // width)) % width
    return _transition_pair(rank, narrow, wide, count)[side]


def _four_level_word(rank: int) -> bytes:
    a, b = _ranked_pair(rank, (8, 248))
    masks = (*divmod(a, 16), *divmod(b, 16))
    return bytes(48 + (masks[i] >> bit & 1) for bit in range(4) for i in (0, 2, 1, 3))


def _five_level_word(m: int, pos: int) -> bytes:
    """Return the 32 high-input bits at a bit-reversed tape position."""
    wide = 65536 - 9998
    if m == 76:
        children = _ranked_pair(
            _transition_rank(pos, 2**32, _pair_peak(m, 5)[1]), (7950, 2048, wide)
        )
    else:
        late = wide * (wide - 1) + 2 * 1024 * wide
        available, start = _repeat_alphabet(m, 5, late)
        rank = _offset_rank(pos, 2**32, late, available, start)
        children = _ranked_pair(rank, (8974, 1024, wide))
    words = tuple(map(_four_level_word, children))
    return bytes(itertools.chain.from_iterable(zip(*words, strict=True)))


def _six_level_word(m: int, pos: int) -> bytes:
    """Return the 64 high-input bits at a depth-six tape position."""
    prefix = 1 << 64
    late = prefix - (10**19 - 2)
    if m >= 139:
        rank = _transition_rank(pos, prefix, _pair_peak(m, 6)[1])
    else:
        available, start = _repeat_alphabet(m, 6, late)
        rank = _offset_rank(pos, prefix, late, available, start)
    wide = 2**32 - (10**9 - 2)
    children = _ranked_pair(rank, (10**9 - 2, wide - 2**31, 2**31))
    words = []
    for child in children:
        a, b = _ranked_pair(child, (7950, 2048, 55538 - 32768, 32768))
        words.append(
            bytes(
                itertools.chain.from_iterable(
                    zip(_four_level_word(a), _four_level_word(b), strict=True)
                )
            )
        )
    return bytes(itertools.chain.from_iterable(zip(*words, strict=True)))


def _group_offset(pos: int, size: int, band: int) -> int:
    """Pair ranks by independent offsets, reserving consecutive prefix pairs."""
    j, side = divmod(pos, 2)
    shift, slot = divmod(j, size)
    group, index = divmod(slot, band)
    group_shift, inner_shift = divmod(shift, band - 1)
    inner_shift += int(inner_shift > 0)
    group = (group + side * group_shift) % (size // band)
    return group * band + (index + side * inner_shift) % band


def _uniform_word(
    depth: int, pos: int, band: int, available: int | None = None, start: int = 0
) -> bytes:
    """Interleave a balanced pair of cyclic child words at this tape position."""
    length = 1 << depth
    alphabet = 1 << length
    children = 1 << (length // 2)
    rank = pos
    if pos >= alphabet:
        suffix = _uniform_suffix(alphabet, band)
        offset = pos - alphabet
        if available is not None and offset >= 2 * available:
            pair, side = divmod(offset - 2 * available, 2)
            repeated = _group_offset(pair, available - start, band)
            offset = 2 * (start + repeated) + side
        rank = alphabet - suffix + _group_offset(offset, suffix, band)
    left, right = _ranked_pair(rank, (children - band, band))
    grandchildren = 1 << (length // 4)
    ranks = [_ranked_pair(child, (grandchildren,)) for child in (left, right)]
    return bytes(48 + (ranks[j % 2][j // 2 % 2] >> (j // 4) & 1) for j in range(length))


def _crossing_mask(depth: int, rank: int) -> int:
    """Interleave a child word with its translate by the group number."""
    if depth == 0:
        return rank
    half = 1 << (depth - 1)
    shift, child = divmod(rank, 1 << half)
    left = _crossing_mask(depth - 1, child)
    right = left ^ shift
    return sum(((left >> j & 1) + 2 * (right >> j & 1)) << (2 * j) for j in range(half))


def _band_word(
    depth: int, pos: int, count: int, band: int, fresh: int | None = None
) -> bytes:
    """Return the word at a tape position of the crossing witness."""
    length = 1 << depth
    masks = 1 << length
    narrow = 10 ** (_digits(masks + 1) - 1) - 2
    wide = masks - narrow
    pair, side = divmod(pos, 2)
    suffix = band * (band - 1)
    if pair >= count:
        offset = pair - count - count % 2
        if offset < 0:
            pair = count - suffix
        elif fresh is not None and offset >= 2 * fresh:
            pair = count - 1
        else:
            # When the terminal diagonal is reserved, omit offset zero.
            if fresh is not None:
                offset += 2 * suffix
            pair = count - suffix + _group_offset(offset, suffix, band)
    off_start = count - wide * (wide - 1)
    if pair < off_start:
        rank = _transition_pair(pair, narrow, wide, count)[side]
    else:
        rank = narrow + _ranked_pair(wide + pair - off_start, (wide - band, band))[side]
    word = _crossing_mask(depth, rank)
    return bytes(48 + (word >> i & 1) for i in range(length))


def _rectangle_pair(index: int, band: int) -> tuple[int, int]:
    """Unrank the off-diagonals of four bands, reserving two rectangles last."""
    last = ((1, 2), (3, 3))
    others = (box for box in itertools.product(range(4), repeat=2) if box not in last)
    for left, right in itertools.chain(others, last):
        size = band * (band - (left == right))
        if index < size:
            shift, slot = divmod(index, band)
            return left * band + slot, right * band + (
                slot + shift + (left == right)
            ) % band
        index -= size
    raise IndexError(index)


def _three_depth_pair(index: int, masks: int, pairs: int, band: int) -> tuple[int, int]:
    """Put four child bands at the end of the wide-wide off-diagonals."""
    narrow = 10 ** (_digits(masks + 1) - 1) - 2
    wide = masks - narrow
    off_start = pairs - wide * (wide - 1)
    if index < off_start:
        return _transition_pair(index, narrow, wide, pairs)
    tail = 4 * band
    tail_start = pairs - tail * (tail - 1)
    if index < tail_start:
        a, b = _ranked_pair(wide + index - off_start, (wide - tail, tail))
        return narrow + a, narrow + b
    a, b = _rectangle_pair(index - tail_start, band)
    return masks - tail + a, masks - tail + b


def _three_depth_mask(depth: int, rank: int) -> bytes:
    """Give each interior shift group every decoder prefix and every child."""
    length = 1 << depth
    half = length // 2
    group, child = divmod(rank, 1 << half)
    left = _crossing_mask(depth - 1, child)
    # Both groups of the reserved cross rectangle need interior high shifts.
    shift = ((group & 3) << (half - 2)) | (group >> 2)
    quarter = length // 4
    if shift >> quarter not in (0, (1 << quarter) - 1):
        shift ^= left >> quarter
    right = left ^ shift
    return bytes(48 + ((left, right)[i % 2] >> (i // 2) & 1) for i in range(length))


def _three_depth_word(depth: int, pos: int, pairs: int, groups: int) -> bytes:
    """Expand one shallow word, including the final repeated deep name."""
    masks = 1 << (1 << depth)
    short = 10 ** (_digits(pairs + 1) - 1) - 2
    middle_pos, bit = divmod(pos, 2)
    group, side = divmod(middle_pos, 2)
    pair = _transition_pair(
        min(group, groups - 1), short, pairs - short, groups, descending=True
    )[side]
    wide = masks + 2 - 10 ** (_digits(masks + 1) - 1)
    band = min(1 << (1 << (depth - 1)), wide // 4)
    return _three_depth_mask(depth, _three_depth_pair(pair, masks, pairs, band)[bit])


def _word_table(n: int, depth: int, word: Callable[[int], bytes]) -> str:
    words = [word(i) for i in _reversed_order(n - depth)]
    return b"".join(
        bytes(block[j] for block in words) for j in range(1 << depth)
    ).decode()


def resource_tables(n: int) -> tuple[str, ...]:
    packing = packing_plan(n)
    if packing is not None:
        depth, band, available, start = packing
        return (
            _word_table(
                n,
                depth,
                partial(
                    _uniform_word, depth, band=band, available=available, start=start
                ),
            ),
        )
    transition = transition_plan(n)
    if transition is not None:
        depth, count, band, fresh, _ = transition
        return (
            _word_table(
                n,
                depth,
                partial(_band_word, depth, count=count, band=band, fresh=fresh),
            ),
        )
    triple = three_depth_plan(n)
    if triple is not None:
        depth, pairs, groups, _ = triple
        return (
            _word_table(
                n, depth, partial(_three_depth_word, depth, pairs=pairs, groups=groups)
            ),
        )
    if 43 <= n <= 141:
        depth, word = (5, _five_level_word) if n <= 76 else (6, _six_level_word)
        return (_word_table(n, depth, partial(word, n)),)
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
