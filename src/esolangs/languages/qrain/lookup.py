"""A prefix writes one answer word onto the tape; suffix inputs address its cells."""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at

_ONE_ARM = ",>+<[->->"
_ZERO_ARM = "]>[->"


def suffix_bits(n: int) -> int:
    """Fit a power-of-two word of at most 12n cells; no prefix below n=4.

    Two prefix bits from n=6: one costs 3 points of size there and 8 at n=7
    ([ablations.one_way_words]).
    """
    if n < 4:
        return n
    return min(n - (1 if n < 6 else 2), (3 * n).bit_length() + 1)


def _cell(row: int, k: int) -> int:
    # Two answer cells follow each scratch queue. Each address bit also
    # advances one group unconditionally so the next read has a fresh queue.
    return 3 * (k - 1 + row // 2) + 1 + row % 2


def _decoder(k: int, gaps: list[int], *, inverted: bool) -> str:
    """Address a pair, read the last bit, then print the answer and ASCII tail."""
    n = len(gaps) - 1
    head = ""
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


def _tour(table: str, n: int, k: int, gaps: list[int], mark: str) -> str:
    """Write the prefix's word as a flag on every ``mark`` and return to it.

    Both arms of a fork finish past the last flag, one cell further a level.
    The one arm's loop exits there on an empty cell, where the zero arm's
    test also fails, so the word is walked back once, not once a word
    ([ablations.one_way_words]).
    """
    ids = subtree_ids(table)
    forks, width = n - k, 1 << k
    base = 2 * forks
    words = [table[i : i + width] for i in range(0, len(table), width)]
    # With no fork nothing is tested, so the walk stops on the last flag.
    end = base + _cell(max(word.rfind(mark) for word in words), k) + (forks > 0)
    out = []
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        depth, index = item
        if depth == forks:
            pos = 0
            for i, bit in enumerate(words[index]):
                if bit == mark:
                    dest = _cell(i, k)
                    out.extend((">" * (dest - pos), "+"))
                    pos = dest
            out.append(">" * (end - base - pos))
            continue
        out.append(",--------" * gaps[depth])
        level = ids[depth + 1]
        zero = 2 * index
        if level[zero] == level[zero + 1]:
            out.append(",>>")
            pending.extend((">", (depth + 1, zero)))
        else:
            out.append(_ONE_ARM)
            pending.extend(("]", ">", (depth + 1, zero)))
            pending.extend((_ZERO_ARM, (depth + 1, zero + 1)))
    out.append("<" * (end + forks - base))
    return "".join(out)


def shorter_lookup(table: str, n: int, tree: str) -> str:
    """Race the word of one flags, and of zero flags, against ``tree``."""
    kept = essential_inputs(table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(table, kept, n)
    n = len(kept)
    k = suffix_bits(n)
    best = tree
    for mark in "10":
        decoder = _decoder(k, gaps, inverted=mark == "0")
        if len(decoder) < len(best):
            best = min(best, _tour(table, n, k, gaps, mark) + decoder, key=len)
    return best
