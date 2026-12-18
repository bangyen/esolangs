"""Write one word of answer bits in the gap before the suffix inputs."""

from collections.abc import Sequence

from esolangs.generation.helpers import move_text, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at

# Each arm enters and leaves two cells right of its parent bit.
_ONE = ">*<[*>*>"
_ZERO = "<<]>[*>"
_JOIN = "<]<"


def suffix_bits(n: int) -> int:
    """Fit the word between the two-cell prefix and the three-cell suffix."""
    k = n.bit_length() - 1
    return k if (1 << k) + k <= n else k - 1


def _move(start: int, end: int) -> str:
    return move_text(start, end, ">", "<")


def _reader(n: int, kept: Sequence[int], high: int, far: int | None) -> str:
    """Move retained bits in input order so each destination is fresh.

    Prefix bits go left to even cells; suffix bits left to every third cell,
    or past the inputs and the word to ``far`` onward.
    """
    pos = 3 * n
    rank = 0
    code: list[str] = []
    for i in range(n):
        source = 3 * i
        if rank == len(kept) or kept[rank] != i:
            code.extend((_move(pos, source), "[*]"))
        else:
            if rank < high:
                dest = 2 * rank
            else:
                dest = 3 * rank if far is None else far + rank - high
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


def _suffix(r: int, k: int, far: int | None) -> str:
    """Fold pairs at doubling distances, retaining the selected bit at the base."""
    base = 2 * (r - k)
    pos = 0
    code: list[str] = []
    for j in range(k):
        bit = 3 * (r - 1 - j) if far is None else far + k - 1 - j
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


def _word_body(
    table: str, n: int, kept: Sequence[int], limit: int, *, wide: bool = False
) -> str | None:
    """A word between the prefix and the suffix bits, or ``wide``.

    A wide word outgrows the gap before the suffix inputs, so the suffix
    bits move past both ([ablations.far_suffix_20261217]).  Its width is
    the larger of bl(r) and (r-1)//2: the best on random tables at
    n=6..16 (bl(r) alone lost 18.1% at n=15; notes/counting/sfsweep.py).
    """
    r = len(kept)
    k = (
        max(1, min(r - 1, max(r.bit_length(), (r - 1) // 2)))
        if wide
        else suffix_bits(r)
    )
    h = r - k
    w = 1 << k
    base = 2 * h
    far = max(3 * n, base + w) if wide else None
    reader = _reader(n, kept, h, far)
    suffix = _suffix(r, k, far)
    transfer = _move(2, base) + "[*" + _move(base, 2) + "*" + _move(2, base) + "]"
    fixed = len(reader) + len(suffix) + len(transfer)
    if fixed >= limit:
        return None
    ids = subtree_ids(table)
    parts: list[str | int] = []
    costs = [fixed, fixed + 1]

    def visit(depth: int, index: int) -> None:
        if depth == h:
            start = index * w
            word = table[start : start + w]
            parts.append(start)
            for polarity, mark in enumerate("10"):
                last = word.rfind(mark)
                costs[polarity] += 2 * max(0, last) + word.count(mark)
            return
        zero = 2 * index
        children = ids[depth + 1]
        if children[zero] == children[zero + 1]:
            parts.append(">>")
            visit(depth + 1, zero)
            parts.append("<<")
        else:
            parts.append(_ONE)
            visit(depth + 1, zero + 1)
            parts.append(_ZERO)
            visit(depth + 1, zero)
            parts.append(_JOIN)

    visit(0, 0)
    if min(costs) + sum(len(p) for p in parts if isinstance(p, str)) >= limit:
        return None
    inverted = costs[1] < costs[0]
    mark = "0" if inverted else "1"
    code = [reader]
    for part in parts:
        if isinstance(part, str):
            code.append(part)
            continue
        pos = 0
        for i, bit in enumerate(table[part : part + w]):
            if bit == mark:
                code.extend((_move(pos, i), "*"))
                pos = i
        code.append(_move(pos, 0))
    code.extend((suffix, "*" if inverted else "", transfer))
    return "".join(code)


def shorter_word(table: str, n: int, limit: int) -> str | None:
    """Return a body shorter than the incumbent after its four-character setters."""
    if limit <= 3 * n:  # Every word reader returns from the end of the input walk.
        return None
    best = None
    kept = essential_inputs(table, n)
    projected = read_at(table, kept, n) if 6 <= len(kept) < n else None
    for wide in (False, True):
        body = _word_body(table, n, range(n), limit, wide=wide)
        if body is not None:
            best, limit = body, len(body)
        if projected is not None:
            shorter = _word_body(projected, n, kept, limit, wide=wide)
            if shorter is not None:
                best, limit = shorter, len(shorter)
    return best
