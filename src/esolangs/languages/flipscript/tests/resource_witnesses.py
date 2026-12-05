"""Witnesses for the finite source maxima."""

from collections.abc import Iterator
from itertools import islice


def _wide_jump_table(n: int) -> str:
    """Fill the last complete mask layer, pairing distant first-encounter ranks."""
    rows = 2
    parents = 1 << (n - 2)
    while (1 << (2 * rows)) - 2 <= parents:
        rows *= 2
        parents //= 2
    masks = (1 << rows) - 2
    words = [f"{mask:0{rows}b}" for mask in range(1, masks + 1)]

    def pairs() -> Iterator[tuple[int, int]]:
        if masks > parents:
            # Introduce two fresh masks until the remaining slots need one each.
            fresh = 2 * (masks - parents)
            yield from ((i, i + 1) for i in range(0, fresh, 2))
            yield from ((i, 0) for i in range(fresh, masks))
        else:
            yield (0, 1)
            yield from ((i, 0) for i in range(2, masks))
            for gap in range(masks - 2, 0, -1):
                for left in range(1, masks - gap):
                    yield left, left + gap
                    yield left + gap, left

    return "".join(words[a] + words[b] for a, b in islice(pairs(), parents))


def packed_witness(n: int) -> str:
    """Alternate wide word differences and distinguish the aligned 128-row blocks."""
    data = bytearray(48 + ((i * (i + 17)).bit_count() % 2) for i in range(1 << n))
    bank = min(512, len(data))
    # Only the last three positions of each 16-row subblock can be reserved.
    for base in range(0, len(data), bank):
        for j, lo in enumerate(range(base, base + bank, 48)):
            end = min(base + bank, lo + 48)
            data[end - 3 : end] = b"111" if j % 2 or end - lo < 48 else b"110"
    free = [i for i in range(min(128, len(data))) if i % 16 < 13]
    for block, base in enumerate(range(0, len(data), 128)):
        for bit in range(n - 7):
            data[base + free[bit]] = 48 + ((block >> bit) & 1)
    if data[:128].count(49) % 2 == 0:
        data[free[-1]] ^= 1
    return data.decode()


def wide_bit(n: int, row: int) -> str:
    """Read one row of the all-width witness without materializing its banks."""
    position = (row >> (n - 60)) % 512
    if position % 16 >= 13:
        return str(int(position % 16 != 15 or position // 48 % 2 or position >= 480))
    prefix = row >> (n - 56)
    selector = (row >> (n - 63)) % 128
    tag = (prefix >> selector) & 1 if selector < 56 else int(selector == 56)
    extra = row & ((1 << (n - 63)) - 1)
    return str(tag ^ (extra.bit_count() % 2))


def resource_tables(n: int) -> tuple[str, ...]:
    """Attain the sizes of the small diagrams and the exactly addressed banks."""
    if 6 <= n <= 62:
        return (packed_witness(n),)
    if n > 62:
        return ("".join(wide_bit(n, row) for row in range(1 << n)),)
    small = (
        "10",
        "1001",
        "11100001",
        "1110110111001010",
        "00010101100110100010110011011110",
    )
    return (small[n - 1],) if 1 <= n <= 5 else ()
