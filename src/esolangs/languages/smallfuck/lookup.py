"""Write one word of answer bits between the prefix and the suffix inputs."""

from collections.abc import Sequence

from esolangs.generation.helpers import move_text
from esolangs.generation.one_way import one_way_tree
from esolangs.generation.projection import essential_inputs, read_at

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


def _word_body(table: str, n: int, kept: Sequence[int], limit: int) -> str | None:
    """Word between the prefix bits and the suffix bits, which move past both.

    Only the cells up to the last mark and one a fork are walked, once back
    for the whole program ([ablations.one_way_words]).
    """
    r = len(kept)
    k = suffix_bits(r)
    h = r - k
    w = 1 << k
    base = 2 * h
    words = [table[i : i + w] for i in range(0, len(table), w)]
    best = None
    for mark in "10":
        span = 1 + max(0, *(word.rfind(mark) for word in words))
        # The forks test the h + 1 cells past the last mark empty, and the
        # suffix folds all w cells however few are marked.
        far = max(3 * n, base + span + h + 1, base + w)
        reader = _reader(n, kept, h, far)
        suffix = _suffix(r, k, far, base + span + h)
        transfer = _move(2, base) + "[*" + _move(base, 2) + "*" + _move(2, base) + "]"
        tail = suffix + ("*" if mark == "0" else "") + transfer
        if len(reader) + len(tail) >= limit:
            continue

        def leaf(index: int, mark: str = mark, span: int = span) -> str:
            pos = 0
            out: list[str] = []
            for i, bit in enumerate(words[index]):
                if bit == mark:
                    out.append(">" * (i - pos) + "*")
                    pos = i
            out.append(">" * (span - pos))
            return "".join(out)

        tree = one_way_tree(table, h, leaf, one=_ONE, zero=_ZERO, fold=">>")
        body = reader + tree + tail
        if len(body) < limit:
            best, limit = body, len(body)
    return best


def shorter_word(table: str, n: int, limit: int) -> str | None:
    """Return a body shorter than the incumbent after its four-character setters."""
    if limit <= 3 * n:  # Every word reader returns from the end of the input walk.
        return None
    best = _word_body(table, n, range(n), limit)
    if best is not None:
        limit = len(best)
    kept = essential_inputs(table, n)
    if 6 <= len(kept) < n:
        projected = _word_body(read_at(table, kept, n), n, kept, limit)
        if projected is not None:
            return projected
    return best
