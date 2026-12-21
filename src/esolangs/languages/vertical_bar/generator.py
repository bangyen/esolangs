"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

Two rows.  The table's complement is written one cell an index, the index 0
cell last, parking the pointer just above it: row 0 writes the first half
and turns down, and row 1 writes the rest leftward and wraps round into the
detours, which are laid out turned 180 degrees.  Each input with
weight ``w`` then writes its bit and tests it; a 1 turns into the other
row, which runs back, moves the pointer ``w`` cells down, and turns back
just before the test, now reading 0.  The pointer ends one cell
above its table cell, so the scratch it wrote never covers the cell read.

The last ``?`` reads the complement: a 1 turns onto a ``0`` and loops in
that column; a 0 passes into a ``?1?`` over ``?1?`` square, which it
enters by writing 1.  Either loop keeps the pointer still, on the answer.
Every cell is written before it is read, so the answers do not depend on
the tape's unstated starting value.

Size:
    O(T) characters: 4*2^k+12k+4n+14 for k >= 1 inputs of nonzero weight,
    2 less for each ignored input after the last read one (2n+18 for
    none); at most 4T+16n+14.  n=4 parity: 142 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.vertical_bar.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, n)
    # Index i's complement sits i + 1 cells below where the inputs start.
    writes = ">".join(table[::-1].translate(_COMPLEMENT)) + ">"
    top: list[TemplateToken] = []
    bottom = []
    # The last input's detour first: rotated, the slots read left to right.
    for weight in reversed(weights):
        top.append(_INPUT)
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top.append("0")
            bottom.append("  ")
            continue
        # Row 1 runs leftward: down ``weight``, clear the landing cell, and set
        # the one above for the two turns back.  An odd row gets a ``?`` that
        # reads the cleared cell; row 0 matches its length with ``><``.
        down = "<" * weight + "0" + "?" * (weight % 2) + ">1"
        top.append(">0?<" + "><" * ((len(down) - 1) // 2) + "?")
        bottom.append("   ?" + down[::-1] + "?")
    top.append("<??1?" + writes[0])
    bottom.append(" 0?1?")
    width = sum(map(len, top))
    # The writes fold: row 0 runs its half rightward and ``1?`` turns down into
    # row 1, which runs the rest leftward and wraps into the detours, turned
    # 180 degrees.  The ``1`` lands on a cell the next write covers.
    first = writes[: (len(table) + 1) & ~1]
    folded = writes[len(first) :][::-1].rjust(len(first) + 1) + "?"
    rotated = (part[::-1] if isinstance(part, str) else part for part in top[::-1])
    row0 = first + "1?" + "".join(bottom).ljust(width)[::-1]
    return layout_fragments((row0.rstrip(), "\n", folded, *rotated))


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout: both rows' columns are fixed by the detours."""
    return request.template_source()
