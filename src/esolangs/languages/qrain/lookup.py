"""A prefix writes one answer word onto the tape; suffix inputs address its cells."""

from collections.abc import Iterator

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at

_ONE_ARM = ",>+<[->->"
_ZERO_ARM = "<<]>[->"
_JOIN = "<]<"


def suffix_bits(n: int) -> int:
    """Fit a power-of-two word of at most 12n cells; one prefix bit from n=4.

    [ablations.wider_word_20261217]: two more bits than bl(3n)-1.
    """
    return n if n < 4 else min(n - 1, (3 * n).bit_length() + 1)


def _cell(row: int, k: int) -> int:
    # Two answer cells follow each scratch queue. Each address bit also
    # advances one group unconditionally so the next read has a fresh queue.
    return 3 * (k - 1 + row // 2) + 1 + row % 2


def _decoder(n: int, k: int, gaps: list[int], *, inverted: bool) -> str:
    """Address a pair, read the last bit, then print the answer and ASCII tail."""
    head = ">" * (2 * (n - k))
    for bit in reversed(range(k - 1)):
        head += ",--------" * gaps[n - 2 - bit]
        head += ",[" + ">" * (3 << bit) + "]>>>"
    # Offsets 0, 1, 2, 3 and 6 hold the last byte, its two possible
    # answer flags, the result bit and the zero-arm guard respectively.
    result = "+" if inverted else "++-"
    return (
        head
        + ",--------" * gaps[n - 1]
        + ",>>>"
        + result
        + ">>>+<<<<<<"
        + "[->>>>>>-<<<<[->+-<]<<]"
        + ">>>>>>[-<<<<<<->[->>+-<<]>>>>>]"
        + "," * gaps[n]
        + "<<<.<<<."
    )


def _pieces(table: str, n: int, k: int, gaps: list[int]) -> Iterator[str]:
    ids = subtree_ids(table)
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            yield item
            continue
        depth, index = item
        if depth == n - k:
            yield table[index << k : (index + 1) << k]
            continue
        if gaps[depth]:
            yield ",--------" * gaps[depth]
        level = ids[depth + 1]
        zero = 2 * index
        if level[zero] == level[zero + 1]:
            yield ",>>"
            pending.extend(("<<", (depth + 1, zero)))
        else:
            yield _ONE_ARM
            pending.extend((_JOIN, (depth + 1, zero), _ZERO_ARM, (depth + 1, zero + 1)))


def shorter_lookup(table: str, n: int, tree: str) -> str:
    """Price both choices of initial result, then emit the shortest winning layout."""
    kept = essential_inputs(table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(table, kept, n)
    n = len(kept)
    k = suffix_bits(n)
    positive = _decoder(n, k, gaps, inverted=True)
    if len(tree) <= len(positive):
        return tree
    pieces = list(_pieces(table, n, k, gaps))
    direct, inverted = len(positive) + 2, len(positive)
    for part in pieces:
        if part[0] not in "01":
            direct += len(part)
            inverted += len(part)
            continue
        ones = part.count("1")
        if ones:
            direct += ones + 2 * _cell(part.rindex("1"), k)
        if ones < len(part):
            inverted += len(part) - ones + 2 * _cell(part.rindex("0"), k)
    if len(tree) <= min(direct, inverted):
        return tree
    mark = "1" if direct <= inverted else "0"
    out = []
    for part in pieces:
        if part[0] not in "01":
            out.append(part)
            continue
        pos = 0
        for i, bit in enumerate(part):
            if bit == mark:
                dest = _cell(i, k)
                out.extend((">" * (dest - pos), "+"))
                pos = dest
        out.append("<" * pos)
    out.append(positive if mark == "0" else _decoder(n, k, gaps, inverted=False))
    return "".join(out)
