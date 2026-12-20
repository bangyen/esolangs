"""Brainfuck lookup: a chunk of rows in cells, updated between two counters."""

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.raw_index import PRINT, chain_inputs, read

#: A pair of rows as a level modulo four: level ``h`` answers input ``b`` as
#: whether ``h - b`` is 1 or 2 modulo four.
_LEVEL = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Highest level, so that each pair has two.
TOP_LEVEL = 7
#: A chain's most chunk inputs: either counter then fits a byte.
CHUNK_BITS = 8


def levels(
    places: list[int],
    weights: list[int] | None = None,
    *,
    low: int = 0,
    change: int = 0,
) -> list[int]:
    """Choose a level from ``low`` up for each place modulo four.

    The path costs least in all from level 0: a step costs its weight for each
    level moved, and ``change`` more if it moves.
    """
    states = {0: 0}
    back = []
    for place, weight in zip(places, weights or [1] * len(places), strict=True):
        following = {}
        origin = {}
        for level in range(low + (place - low) % 4, TOP_LEVEL + 1, 4):
            following[level], origin[level] = min(
                (
                    cost + weight * abs(level - before) + change * (level != before),
                    before,
                )
                for before, cost in states.items()
            )
        states = following
        back.append(origin)
    level = min(states, key=lambda at: (states[at], at))
    path = []
    for origin in reversed(back):
        path.append(level)
        level = origin[level]
    return path[::-1]


def _change(amount: int) -> str:
    return "+" * amount if amount > 0 else "-" * -amount


def _chain(rows: str, cells: int) -> str:
    """Write the counted chunk and finish on the empty cell past its marker.

    The left counter is one before the base cell, the cells follow it, then
    the right counter and the marker.  Walks alternate, each taking one off
    the counter it leaves, so the two hold half the index each; an empty one
    skips the rest.  Both are then empty, and only the marker tells them
    apart: the closing loop walks back from the right counter to the base.
    """
    width = 2 * cells
    paths = [
        levels([_LEVEL[rows[at : at + 2]] for at in range(2 * cell, len(rows), width)])
        for cell in range(cells)
    ]
    out = [*(">" + _change(path[0]) for path in paths), ">"]
    chunks = len(rows) // width
    for chunk in range(1, chunks):
        moves = [_change(path[chunk] - path[chunk - 1]) for path in paths]
        if chunk % 2:
            out += ["[-", *("<" + move for move in reversed(moves)), "<<"]
        else:
            out += ["[->", *(">" + move for move in moves), ">"]
    out += ["]" * (chunks - 1), ">[-", "<" * (cells + 2), "]", ">" * (cells + 3)]
    return "".join(out)


def chunk_inputs(inputs: int) -> int:
    """Return how many of the essential inputs count chunks."""
    return min(CHUNK_BITS, (inputs + 1) // 2)


def two_counter_lookup(table: str, n: int) -> str:
    """Look the row up; needs eight essential inputs.

    The first of them count chunks, the rest but the last
    pick a chunk's cell and the last its row.  Every loop is flat or in a run
    that closes together on an empty cell, so pairing brackets in order of
    occurrence agrees.
    """
    kept = essential_inputs(table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(table, kept, n)
    chunk = chunk_inputs(len(kept))
    cells = 1 << (len(kept) - 1 - chunk)
    reads = ["," * gap + read() for gap in gaps[:-1]]

    # Fold all but the last of the chunk's inputs into a count y, a cell right
    # an input, then add y to the left counter and to that input on the right.
    out = [chain_inputs(gaps[: chunk - 1])]
    out += [">" * (cells + 1), reads[chunk - 1], ">+", "<" * (cells + 2)]
    out += ["[-<+", ">" * (cells + 2), "+", "<" * (cells + 1), "]"]
    out.append(_chain(table, cells))

    # Reads walk the head over empty cells to the one this far past the pair's.
    for rank, text in enumerate(reads[chunk:-1]):
        out += [text, "[", ">" * (cells >> rank + 1), "]"]
    away = cells + 2
    out += ["<" * away, "[-", ">" * away, "+", "<" * away, "]", ">" * away]
    # One over the level less the last input: each even count flips the answer.
    out += ["+>", reads[-1], "[-<->]", "," * gaps[-1] + "[-]" * (gaps[-1] > 0), "<"]
    for count_ in range(1, TOP_LEVEL + 2):
        flip = ">+<" if count_ % 4 == 2 else ">-<" if count_ % 4 == 0 else ""
        out.append("[-" + flip)
    out += ["]" * (TOP_LEVEL + 1), ">", PRINT]
    return "".join(out)
