"""Write one word of answer bits between the prefix and the suffix inputs."""

from collections.abc import Sequence

from esolangs.generation.helpers import move_text
from esolangs.generation.one_way import one_way_tree
from esolangs.generation.projection import read_at
from esolangs.generation.template import TemplateLayout, layout_fragments
from esolangs.languages.smallfuck.walk import SLOT

_ONE = ">*<[*>*>"
_ZERO = "]>[*>"


def suffix_bits(n: int) -> int:
    """Two prefix bits at least; the best width on random tables at n=6..16."""
    return min(n - 2, max(n.bit_length(), (n - 1) // 2))


def _move(start: int, end: int) -> str:
    return move_text(start, end, ">", "<")


def _reader(n: int, kept: Sequence[int], high: int, far: int) -> str:
    """Move retained bits in input order so each destination is fresh.

    Prefix bits go left to even cells; suffix bits past the inputs and the
    word to ``far`` onward.
    """
    pos = 3 * n
    rank = 0
    code: list[str] = []
    for i in range(n):
        source = 3 * i
        if rank == len(kept) or kept[rank] != i:
            code.extend((_move(pos, source), "[*]"))
        else:
            dest = 2 * rank if rank < high else far + rank - high
            rank += 1
            if source == dest:
                continue
            code.extend(
                (
                    _move(pos, source),
                    "[*",
                    _move(source, dest),
                    "*",
                    _move(dest, source),
                    "]",
                )
            )
        pos = source
    code.append(_move(pos, 0))
    return "".join(code)


def _suffix(r: int, k: int, far: int, pos: int) -> str:
    """From ``pos``, fold pairs at doubling distances onto the base cell."""
    base = 2 * (r - k)
    code: list[str] = []
    for j in range(k):
        bit = far + k - 1 - j
        stride = 1 << j
        code.extend((_move(pos, bit), "[*"))
        pos = bit
        for offset in range(0, 1 << k, 2 * stride):
            low = base + offset
            high = low + stride
            code.extend(
                (
                    _move(pos, low),
                    "[*]",
                    _move(low, high),
                    "[*",
                    _move(high, low),
                    "*",
                    _move(low, high),
                    "]",
                )
            )
            pos = high
        code.extend((_move(pos, bit), "]"))
        pos = bit
    # Cell 2 may still hold a prefix bit after an equal-child fold.
    code.extend((_move(pos, 2), "[*]"))
    return "".join(code)


def word_lookup(table: str, n: int, used: list[int]) -> TemplateLayout | None:
    """Return the template with words between the leading and the last used inputs.

    The last bits move past both.  Only the cells up to the last mark and one a
    fork are walked, once back for the whole program ([ablations.one_way_words]).
    """
    r = len(used)
    if r < 3:
        return None
    rows = read_at(table, used, n)
    k = suffix_bits(r)
    h = r - k
    w = 1 << k
    base = 2 * h
    words = [rows[i : i + w] for i in range(0, len(rows), w)]
    span = 1 + max(word.rfind("1") for word in words)
    # The forks test the h + 1 cells past the last mark empty, and the
    # suffix folds all w cells however few are marked.
    far = max(3 * n, base + span + h + 1, base + w)

    def leaf(index: int) -> str:
        flags = words[index].ljust(span, "0")[:span]
        return "".join("*>" if flag == "1" else ">" for flag in flags)

    tree = one_way_tree(rows, h, leaf, one=_ONE, zero=_ZERO, fold=">>")
    suffix = _suffix(r, k, far, base + span + h)
    answer = _move(2, base) + "[*" + _move(base, 2) + "*" + _move(2, base) + "]"
    body = _reader(n, used, h, far) + tree + suffix + answer
    return layout_fragments((*(SLOT, ">>>") * n, body))
