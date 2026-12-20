"""Write a word of four-answer values, then walk to one and shift its answer out.

Cell 0 is the start, which ``d`` returns to.  The word lies left of it, four
rows a cell, and a set address bit moves half the word further left:
``ia``, the move, ``zb``.  The cell it lands on is the last one skipped, so
it may be zeroed and takes the next bit.  The last two bits halve the value
beside the pointer, whose parity is the answer.

Only a value's low four bits count, so each takes the shortest text of its
residue, some below zero; ``_OFFSETS`` lifts the chosen one first.

Leading inputs past the word fork on cell 0.  The one arm ends on cell 1
and the skip stays on cell 0, so two cells on lies either an empty cell or
the marker in cell 2, which starts the zero arm.
"""

from functools import cache

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import essential_inputs, read_at

#: The shortest text that builds each residue modulo 16 from zero.
_VALUES = (
    *("", "ps", "p", "pps", "pp", "ppps", "ppp", "pts"),
    *("pt", "cs", "ptp", "pcs", "st", "sss", "ss", "s"),
)
#: Multiples of eight that lift every value of ``_VALUES`` to zero or more.
_OFFSETS = {8: "pt", 16: "ptpt"}


@cache
def _moves(limit: int) -> tuple[str, ...]:
    """Return the shortest text moving left by each distance up to ``limit``.

    One move is ``c`` runs of 7 on an ``l``, then ``t`` runs of 3.  Taking the
    longest move first cost 24 more characters over the powers through 256.
    """
    runs = [
        (7**c + (3 ** (t + 1) - 3) // 2, "c" * c + "l" + "t" * t)
        for c in range(limit.bit_length() // 2 + 1)
        for t in range(limit.bit_length())
    ]
    texts = [""]
    for cells in range(1, limit + 1):
        options = [run + texts[cells - size] for size, run in runs if size <= cells]
        texts.append(min(options, key=lambda text: (len(text), text)))
    return tuple(texts)


def _word(table: str, offset: int) -> str:
    """Return the moves and values of ``table``, ending on the last value."""
    left = _moves(len(table) // 4)
    parts: list[str] = []
    last, held = -1, -1
    for at in range(0, len(table), 4):
        value = (int(table[at : at + 4][::-1], 2) - offset) % 16
        text = _VALUES[value]
        if text:
            entry = at // 4
            # ``w`` copies the neighbour just written.
            again = last == entry - 1 and held == value and len(text) > 1
            parts.append(left[entry - last] + ("w" if again else text))
            last, held = entry, value
    return "".join(parts)


def _forks(table: str, levels: int, gaps: list[int], offset: int) -> str:
    """Return the fork tree over the first ``levels`` inputs, words as leaves."""
    ids = subtree_ids(table)
    width = len(table) >> levels

    def arm(depth: int, index: int) -> str:
        if depth == levels:
            return _word(table[index * width : (index + 1) * width], offset)
        read = "i" * (gaps[depth] + 1)
        below = ids[depth + 1]
        one = arm(depth + 1, 2 * index + 1)
        if below[2 * index] == below[2 * index + 1]:
            return read + one
        # A word leaves the bit in cell 0, still zero here; a fork may not.
        home = "d" if depth == levels - 1 else "drl"
        zero = arm(depth + 1, 2 * index)
        return f"{read}a{one}drlbrad{zero}{home}b"

    return ("rsd" if levels else "") + arm(0, 0)


def word_lookup(truth_table: str, n: int) -> str:
    """Return the shortest lookup over both polarities and offsets.

    A word holds at most 4n^2 rows, which keeps the commands poly n.  Needs
    two essential inputs.
    """
    kept = essential_inputs(truth_table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(truth_table, kept, n)
    width = min(len(kept), (4 * n * n).bit_length() - 1)
    levels = len(kept) - width
    reads = ["i" * (gap + 1) + "a" for gap in gaps[levels:-1]]
    left = _moves(1 << (width - 2))
    address = "".join(
        f"{read}{left[1 << (width - 3 - rank)]}zb"
        for rank, read in enumerate(reads[:-2])
    )
    found = []
    for flip in ("", "sk"):
        word = table.translate({48: 49, 49: 48}) if flip else table
        for offset, lift in _OFFSETS.items():
            found.append(
                f"{_forks(word, levels, gaps, offset)}d{address}l{lift}rl"
                f"{reads[-2]}lhhrlzb{reads[-1]}lhrlzb{'i' * gaps[-1]}"
                f"qhaslssrlbl{flip}o"
            )
    return min(found, key=len)
