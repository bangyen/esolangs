"""Tables attaining the mask lookup and the three-bit literal tree."""

from esolangs.languages.forbin.generator import mask_inputs
from tests.proofs._witness_builders import _forbin_worst


def tag_cut(n: int, k: int) -> tuple[int, int, int, int]:
    """Word height, pair-index bits, halfword-tag bits and region-index bits."""
    width = 1 << k
    regions = min(8, n - k - width)
    for height in range(k + 1, n):
        pairs = n - height - 1
        tag = min(pairs - 1, (width - 2) << (height - k - 1))
        if pairs > regions and 2 * tag >= pairs:
            return height, pairs, tag, regions
    raise ValueError("no paired word cut")


def tagged_table(n: int, k: int) -> str:
    """Reserve one dictionary region; pair distinct tagged words everywhere else."""
    width = 1 << k
    height, pairs, tag, regions = tag_cut(n, k)
    alphabet = 1 << tag
    half = 1 << (height - 1)
    children = 1 << (width // 2)
    required = [
        f"{i:0{width}b}" for i in range(children**2) if i // children != i % children
    ]
    slots = 1 << (n - regions - k)
    parts = ["".join(required) + required[-1] * (slots - len(required))]

    def halfword(index: int) -> str:
        # High and middle bits differ. Each chunk names a widest unequal mask.
        chunks = []
        low = (1 << (width // 2 - 1)) - 1
        for _ in range(half // width):
            index, payload = divmod(index, 1 << (width - 2))
            word = (
                (1 << (width - 1))
                + ((payload >> (width // 2 - 1)) << (width // 2))
                + (payload & low)
            )
            chunks.append(f"{word:0{width}b}")
        return "".join(chunks)

    per_region = 1 << (pairs - regions)
    for region in range(1, 1 << regions):
        words = []
        for i in range(region * per_region, (region + 1) * per_region):
            offset, first = divmod(i, alphabet)
            words.append(halfword(first) + halfword((first + offset) % alphabet))
        parts.extend(("".join(words), "".join(words[1:]), words[0]))
    return "".join(parts)


def resource_tables(n: int) -> tuple[str, ...]:
    if n < 6:
        original = _forbin_worst(n)
        if n == 5:
            return (original, "00000000111111110000000100000010")
        return (original,)
    # Four-row masks attain P while k = 2; from n = 14 (k = 3) the listed
    # words reach 9,086 of 10,272 and only the tagged family attains it.
    if mask_inputs(n) == 2:
        front = "".join(f"{i:04b}" for i in range(16) if i // 4 != i % 4)
        words = "".join(f"{i + 1:016b}" for i in range(1 << (n - 4)))
        table = (front + words)[: 1 << n]
    else:
        table = tagged_table(n, mask_inputs(n))
    return table, "1" + "0" * ((1 << n) - 1)
