"""Write a word of eight-answer values, then walk to one and shift its answer out.

Cell 0 is the start, which ``d`` returns to.  The word lies left of it, eight
rows a cell, and a set address bit moves half the word further left:
``ia``, the move, ``zb``.  The cell it lands on is the last one skipped, so
it may be zeroed and takes the next bit.  The last three bits halve the value
beside the pointer, whose parity is the answer.

Only a value's low eight bits count, so each takes the shortest text that turns
what its cell holds into its residue: 0, or on a filled tape a countdown.

Leading inputs past the word fork on cell 0.  The one arm ends on cell 1
and the skip stays on cell 0, so two cells on lies either an empty cell or
the marker in cell 2, which starts the zero arm.
"""

from collections.abc import Sequence
from functools import cache

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import read_at

#: Texts of one repeated command by how often it runs, and what a run adds.
_RUNS = {1: "{}", 4: "{}t", 13: "{}tt", 7: "c{}", 10: "c{}t", 49: "cc{}"}
_STEPS = [
    (step * times, form.format(command))
    for command, step in (("p", 2), ("s", -1))
    for times, form in _RUNS.items()
]

#: No cell ends above this, as the last loop counts down half of it.
_TOP = 4095


@cache
def _texts(start: int) -> dict[int, tuple[str, int]]:
    """Return the shortest text that turns ``start`` into each residue modulo 256.

    Breadth first over sums, halves, squares and zero, with the value reached.
    """
    found: dict[int, tuple[str, int]] = {}
    seen: set[int] = set()
    layers: list[dict[int, str]] = [{start: ""}]
    while len(found) < 256:
        layer = layers.pop(0)
        layers += [{} for _ in range(4 - len(layers))]
        for value, text in layer.items():
            if value in seen:
                continue
            seen.add(value)
            if 0 <= value <= _TOP:
                found.setdefault(value % 256, (text, value))
            following = [(value + step, run) for step, run in _STEPS]
            following += [(value >> 1, "h"), (value >> 4, "ht"), (0, "z")]
            following.append((value * value, "k"))
            for reached, run in following:
                if -256 <= reached <= _TOP and reached not in seen:
                    layers[len(run) - 1].setdefault(reached, text + run)
    return found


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


def _filled(cells: int) -> list[tuple[str, int]]:
    """Return the text that leaves a countdown over the word's cells, and its top.

    A cell that is not 0 has more short texts: sums, a half and a square differ.
    """
    texts = {value: text for text, value in _texts(0).values() if value >= cells}
    # In order of length: the least top of the shortest, as a large one has no square.
    shortest = len(next(iter(texts.values())))
    top = min(value for value, text in texts.items() if len(text) == shortest)
    return [(f"{texts[top]}alwsbd", top)]


def _word(table: str, top: int) -> str:
    """Return the moves and values of ``table``, ending on the last value.

    Entry ``e`` starts as ``top - 1 - e``, or as 0 on a tape not filled.
    """
    left = _moves(len(table) // 8)
    parts: list[str] = []
    last = -1
    for entry in range(len(table) // 8):
        rows = int(table[8 * entry : 8 * entry + 8][::-1], 2)
        if text := _texts(max(0, top - 1 - entry))[rows][0]:
            parts.append(left[entry - last] + text)
            last = entry
    return "".join(parts)


def _forks(table: str, levels: int, gaps: list[int], top: int) -> str:
    """Return the fork tree over the first ``levels`` inputs, words as leaves."""
    ids = subtree_ids(table)
    width = len(table) >> levels

    def arm(depth: int, index: int) -> str:
        if depth == levels:
            return _word(table[index * width : (index + 1) * width], top)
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


def word_lookup(truth_table: str, n: int, kept: Sequence[int]) -> list[str]:
    """Return the lookups on either tape, none below three ``kept`` inputs.

    A word holds at most 4n^2 rows, which keeps the commands poly n.
    """
    if len(kept) < 3:
        return []
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(truth_table, [*kept], n)
    width = min(len(kept), (4 * n * n).bit_length() - 1)
    levels = len(kept) - width
    reads = ["i" * (gap + 1) + "a" for gap in gaps[levels:-1]]
    cells = 1 << (width - 3)
    left = _moves(cells)
    address = "".join(
        f"{read}{left[cells >> (rank + 1)]}zb" for rank, read in enumerate(reads[:-3])
    )
    halves = "".join(
        f"{read}l{run}rlzb"
        for read, run in zip(reads[-3:], ("ht", "hh", "h"), strict=True)
    )
    return [
        f"{fill}{_forks(table, levels, gaps, top)}d{address}{halves}"
        f"{'i' * gaps[-1]}qhaslssrlblo"
        for fill, top in (("", 0), *_filled(cells))
    ]
