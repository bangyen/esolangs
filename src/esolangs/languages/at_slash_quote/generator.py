"""``_@/"`` Boolean program generator: the data pointer walks to a table cell.

The instruction pointer runs once along the tile's first row.  A read test
``,|`` at an even column x of row 2 faces down-right at a ``0``, so a 0 turns
the data pointer down and a 1 leaves it diagonal: after k ``^`` it stands at x
or x + k.  With 4 | k that is row 2 again, where a second ``|`` turns only the
diagonal pointer and seven ``~`` restore the heading.  The last test moves 3
to the table in row 1.  The first starts in row 0, so it moves 2.  For 0110:

    ~,|^^|~~~~~~~,|^^^._
    0011 0
    0 0
     0 0

A symmetric table moves 4 for each 1 and holds m + 1 outputs, each twice.  An
ignored input is read into a cell the next read overwrites, or after the
last test.  A constant half of the first essential input is steered to an odd
column, where no read test fires, so every walk from it ends on one cell.

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, or 4(T/2+10n+5) with a constant
    half from n=5; O(n) symmetric: 56n-16 cells from n=5;
    n=4 parity: 104 chars, n=10 random 1847: 4,196 chars.

Decisions:
    A table has no subtrees to share.  The walk reads no cell of another tile
    that an earlier read changed, so it does not matter whether a write shows
    in every tile.
"""

from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import essential_inputs, read_at, reflected_table
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_RESTORE = "~" * 7


def at_slash_quote(truth_table: str) -> str:
    """Build a ``_@/"`` tile printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        return f",{truth_table[0]}{',' * (n - 1)}^._"
    if len(kept) == 1:
        tail = "," * (n - 1 - kept[0])
        return _one_input(truth_table[0], "," * kept[0], tail)
    table = read_at(truth_table, kept, n)
    walks = [_walk(table, kept, n)]
    half = len(table) // 2
    constant = constant_span_test(table)
    # Steering saves 2^(m-1) columns and costs nine: one too many at m = 4.
    for side in range(2 if len(kept) > 4 else 0):
        if constant(side * half, (side + 1) * half):
            live = table[(1 - side) * half : (2 - side) * half]
            # The other half is constant, so ``live`` keeps every later input.
            used = essential_inputs(live, len(kept) - 1)
            live = read_at(live, used, len(kept) - 1)
            inputs = [kept[0], *(kept[i + 1] for i in used)]
            walks.append(_walk(live, inputs, n, (str(side), table[side * half])))
    return min(walks, key=grid_rank)


def _walk(
    table: str, inputs: list[int], n: int, steer: tuple[str, str] | None = None
) -> str:
    """Walk ``table`` over the last of ``inputs``, which are read in order.

    ``steer`` is the first input's constant side and its output.
    """
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    head, left, last = "~", 0, 3
    if steer is not None:
        # From (1, 1) the constant side drops to column 1 and the live one
        # crosses to column 4, where the 0 equals the 0 ahead.
        head = f"~^{reads.pop(0)}^^^|{_RESTORE}"
        head = f"{head[:4]}0{head[4:]}"
        left, last = 4, 7
    count = len(reads)
    # At four inputs both walks are 52 columns wide.
    outputs = symmetric_outputs(table, count) if count > 4 else None
    if outputs is not None:
        start, spacing, offsets = left + 2, 4, [4] * (count - 1)
        zeros, ones = outputs[:-1], outputs[1:]
    else:
        start, spacing, offsets = left, 2, [2 << i for i in range(count - 1)]
        # The first input moves least, so it is the column's lowest bit.
        table = reflected_table(table, count)
        zeros, ones = table[: len(table) // 2], table[len(table) // 2 :]
    tail = "," * (n - 1 - inputs[-1])
    stages = [f"{read}{'^' * k}|" for read, k in zip(reads, offsets, strict=False)]
    stages.append(f"{reads[-1]}{tail}{'^' * last}._")
    code = head + "^" * (start - left) + _RESTORE.join(stages)

    end = start + sum(offsets)
    cells = [" "] * (end + last + 1)
    cells[left + 1] = "0"
    cells[start : end + 1 : spacing] = zeros
    cells[start + last :: spacing] = ones
    marks = ["0", " "] * (end // 2 + 1)
    below = " " + "".join(marks[:-1])
    if steer is not None:
        marks[2], cells[end + last - 3] = steer
    rows = ("".join(cells), "".join(marks).rstrip(), below)
    return "\n".join([code, *rows])


def _one_input(first: str, lead: str, tail: str) -> str:
    """Print the one essential input, or its complement when ``first`` is 1."""
    if first == "1":
        # A 1 equals the literal ahead and turns onto the 0 below it.
        reads = f"{lead},"
        return f"{reads[0]}1{reads[1:]}|{tail}^._\n 0"
    if not tail:
        return f"{lead},._"
    return f"{lead},^{tail}~~~~^._"


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
