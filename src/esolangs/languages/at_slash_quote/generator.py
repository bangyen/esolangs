"""``_@/"`` Boolean program generator: the data pointer walks to a table cell.

The instruction pointer runs once along the tile's first row.  A read test
``,|`` at an even column x of row 2 faces down-right at a ``0``, so a 0 turns
the data pointer down and a 1 leaves it diagonal: after k ``^`` it stands at x
or x + k.  With 4 | k that is row 2 again, where a second ``|`` turns only the
diagonal pointer and seven ``~`` restore the heading.  The last test moves 3
to the table in row 1.  The first starts in row 0, so it moves 2, or 5 where it
is the last too.  For 0110:

    ~,|^^|~~~~~~~,|^^^._
    0011 0
    0 0
     0 0

From six inputs or so the last three pick one of eight cells instead, so two
rows hold the table in half the columns (:func:`_blocks`).  Inputs the table
cannot tell apart share a weight (:func:`_summed`): a symmetric table holds
m + 1 answers, each twice.  A table a small state machine answers is walked by
one block a state (:func:`~esolangs.languages.at_slash_quote.walk.walked`).

An ignored input is read into a cell the next read overwrites, or after the
last test.

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, 4(T/2+14n-5) from n=6; n=4 parity:
    104 chars, n=10 random 1847: 2,283 chars.

Decisions:
    A table has no subtrees to share.  The walk reads no cell of another tile
    that an earlier read changed, so it does not matter whether a write shows
    in every tile.
"""

from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    read_at,
    reflected_table,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.at_slash_quote.walk import most_states, walked
from esolangs.runtime._program import Program

_RESTORE = "~" * 7

#: From a mark's column, heading right: the first digit turns the pointer if it
#: is the 0 ahead, and each later one if it equals the one before, which ``/``
#: carries along.  The eight paths end on the eight cells a mark spans in the
#: two table rows, none of them written on the way.
_BLOCK = ("~/^", "~/^/^/", "~~^^~~^^^^^^")
#: Where the paths end, by the three digits: columns and rows from the mark.
_BLOCK_CELLS = ((6, 5), (4, -1), (2, -5), (4, 1), (5, -5), (-1, -3), (3, -5), (5, 1))


def at_slash_quote(truth_table: str) -> str:
    """Build a ``_@/"`` tile printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        return f",{answer}{',' * (n - 1)}^._"
    kept = essential_inputs(truth_table, n)
    table = read_at(truth_table, kept, n)
    drawn = [_binary(table, kept, n)]
    if (lookup := counted_lookup(WeightedLookup((1,) * len(kept), table))) is not None:
        drawn.append(_summed(lookup, kept, n))
    if len(kept) > 3:
        drawn.append(_blocks(table, kept, n))
    best = min(drawn, key=grid_rank)
    # The last input is the machine's first: the pointer climbs from it.
    backwards = read_at(truth_table, kept[::-1], n)
    states = min(most_states(grid_rank(best)[0]), STATES)
    if states > 1 and (found := machine(backwards, states)) is not None:
        best = min(best, walked(found, kept, n), key=grid_rank)
    return best


def _binary(table: str, inputs: list[int], n: int) -> str:
    """Move input i by ``2 << i``, the last one onto its half of the table."""
    offsets = [2 << i for i in range(len(inputs) - 1)]
    # The first input moves least, so it is the column's lowest bit.
    table = reflected_table(table, len(inputs))
    half = len(table) // 2
    return _walk(inputs, n, offsets, (table[:half], table[half:]), 2)


def _summed(lookup: WeightedLookup, inputs: list[int], n: int) -> str:
    """Move an input 4 a unit of its weight, along the answers by weighted sum."""
    *weights, last = lookup.weights
    answers = lookup.table
    # The last input steps onto its own copy of the answers, its weight on.
    halves = (answers[: len(answers) - last], answers[last:])
    return _walk(inputs, n, [4 * weight for weight in weights], halves, 4)


def _walk(
    inputs: list[int], n: int, offsets: list[int], halves: tuple[str, str], spacing: int
) -> str:
    """Walk over ``inputs``: each but the last moves its offset right and down.

    ``halves`` are the answers by the last input, ``spacing`` columns apart.
    """
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    stages = [f"{read}{'^' * k}|" for read, k in zip(reads, offsets, strict=False)]
    # On to the answers in row 1: from row 2, or row 0 where one input is all.
    last = 3 if offsets else 5
    stages.append(f"{reads[-1]}{',' * (n - 1 - inputs[-1])}{'^' * last}._")
    # The first input starts in row 0, two cells short of row 2.
    begin = spacing - 2
    end = begin + sum(offsets)
    cells = [" "] * (end + last + 1)
    cells[1] = "0"
    cells[begin : end + 1 : spacing] = halves[0]
    cells[begin + last :: spacing] = halves[1]
    marks = "0 " * (end // 2 + 1)
    code = "~" + "^" * begin + _RESTORE.join(stages)
    return "\n".join([code, "".join(cells), marks.rstrip(), f" {marks[:-1]}"])


def _blocks(table: str, inputs: list[int], n: int) -> str:
    """Walk to a block of eight cells, then pick one by the last three inputs.

    Row 2 holds a mark ``0`` every fourth column, and blanks: a test at the
    cell before a mark, heading right, turns at a ``0``.  Four steps leave the
    cell that was written, on either heading.  The move lands on the same column
    of a block, where the straight pointer, turned left, sees equal blanks and
    the other a digit of row 1, so ``|`` joins their headings.
    """
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    steps = len(inputs) - 3
    stages = [
        f"{read}^^^^~{'^' * (4 << i)}~~~|~~~" for i, read in enumerate(reads[:steps])
    ]
    tail = "," * (n - 1 - inputs[-1])
    first, second, third = reads[steps:]
    code = (
        f"^~^^{_RESTORE}{''.join(stages)}{first}{_BLOCK[0]}/{second}{_BLOCK[1]}"
        f"{third}{tail}{_BLOCK[2]}._"
    )
    origin = 3 + 4 * steps
    rows = {1: ["0"] * len(code), 3: ["0"] * len(code)}
    last = 0
    for index, bit in enumerate(table):
        walk, block = divmod(index, 8)
        column = origin + sum(
            4 << i for i in range(steps) if walk >> (steps - 1 - i) & 1
        )
        x, y = _BLOCK_CELLS[block]
        rows[(y + 2) % 4][(column + x) % len(code)] = bit
        last = max(last, column + x)
    marks = "".join("0" if x % 4 == 0 else " " for x in range(origin + (4 << steps)))
    return "\n".join(
        [
            code,
            "".join(rows[1][: last + 1]),
            marks.rstrip(),
            "".join(rows[3][: last + 1]),
        ]
    )


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
