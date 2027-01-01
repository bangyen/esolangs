"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

A read takes two rows.  The table's complement is written one cell an index,
the index 0 cell last, parking the pointer just above it: the start turns onto
row 1, whose right end writes them leftward, on into the detours, which are laid
out turned 180 degrees.  Each input with weight ``w`` then writes its bit and
tests it; a 1 turns into the other row, which runs back, moves the pointer ``w``
cells down, and turns back just before the test, now reading 0.  The pointer ends
one cell above its table cell, so the scratch it wrote never covers the cell read.

The corner (:mod:`.corner`) reads the complement and turns it into the answer in
one of two loops, which keep the pointer still.  Every cell is written before it
is read, so the answers do not depend on the tape's unstated starting value.

The dump at the repeat is the whole configuration, and an answer's is one text at
every table and n: the corner is the same two rows at the grid's top left in every
program, and every tape cell but the answer's ends 0.  Before the last read a fixed
sweep (:func:`_sweep`) clears the cells on both sides of the one read and comes
back, as far as the table reaches, three characters a cell.  Its two
candidates, each route drawn with both: the detours clear the cells they pass
(``0<`` for ``<``), so the sweep need clear only the cells not yet passed; or
they move as before and the sweep clears both sides.

The weights are those of the row number, or of a sum of either sign that decides
the table.  The page's grid has no blank cell, so each blank is filled with an
instruction that does nothing where it stands (:mod:`.fill`).  The banded pages,
the row pages and the state walk, which folded a long table into a squarer grid,
went on 2026-12-31: their blanks met the pointer over a 0 on one pass and a 1 on
another, where no instruction is inert (docs/roadmap.md).

Size:
    O(T) cells: 180 at n=4 parity, 14,522 at n=10 random 1847; n=4 parity: 181 chars.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    read_at,
    readings,
    signed_sum,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.vertical_bar.corner import CORNER, CORNER_LOW
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.fill import filled

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layouts(truth_table: str) -> list[TemplateLayout]:
    """Draw the table by every route that reads it."""
    n = _validate_truth_table(truth_table)
    drawn: list[TemplateLayout] = []
    for used in readings(truth_table, n):
        table = read_at(truth_table, used, n)
        # The row number always decides the table; a sum may with fewer outputs.
        sums = [([1 << i for i in reversed(range(len(used)))], table)]
        if (summed := signed_sum(table, len(used))) is not None:
            sums.append((list(summed.weights), summed.outputs))
        for signed, outputs in sums:
            weights = [0] * n
            for i, weight in zip(used, signed, strict=True):
                weights[i] = weight
            drawn.extend(
                _drawn(weights, outputs, clear=clear) for clear in (True, False)
            )
    return drawn


def _filled_layouts(truth_table: str) -> list[TemplateLayout]:
    """The layouts, each blank filled; abort where one cannot be."""
    kept = [filled(layout) for layout in _layouts(truth_table)]
    if None in kept:
        raise AssertionError("a blank met the pointer over both values")
    return [layout for layout in kept if layout is not None]


def _layout(truth_table: str) -> TemplateLayout:
    """Return the layout that covers the least area."""
    layouts = _filled_layouts(truth_table)
    return min(layouts, key=lambda layout: grid_rank(layout.source))


#: Top-row code and, under it, its row-0 columns.
type _Part = tuple[list[TemplateToken], list[str]]


def _detour(test: TemplateToken, body: str) -> _Part:
    """Test ``test``'s cell and, on a 1, run ``body`` in the other row.

    ``body`` is any code of odd length, free of turns, that ends ``0``,
    ``>1``: the return path steps back onto the 0 and passes the test.
    """
    pad = "><" * ((len(body) - 1) // 2)
    return [test, ">0?<" + pad + "?"], ["   ?" + body[::-1] + "?"]


def _reads(weights: Sequence[int], *, clear: bool = True) -> _Part:
    """Read the inputs, the last first: rotated, the slots read left to right.

    Where ``clear``, each move clears the cell it leaves, and the next input's
    ``>0`` the 1 above the last landing: only the last detour leaves a 1.
    """
    top: list[TemplateToken] = []
    bottom = []
    for weight in reversed(weights):
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top += [_INPUT, "0"]
            bottom.append("  ")
            continue
        # Down ``weight``, clear the landing cell, and set the one above for
        # the two turns back.  An odd body gets a ``?`` that reads the cleared
        # cell.  A negative weight goes up on a 1, then down either way.  With
        # ``clear`` each cell passed is cleared, the body is odd as it stands,
        # and a negative weight's way down first clears the 1 its body set.
        span = abs(weight)
        if clear:
            body = ("0" + "<>"[weight < 0]) * span + "0>1"
        else:
            body = "<>"[weight < 0] * span + "0" + "?" * (span % 2) + ">1"
        over, under = _detour(_INPUT, body)
        top += over
        bottom += under
        if weight < 0:
            top.append((">0<" + "0<" * span) if clear else "<" * span)
            bottom.append(" " * (len(top[-1])))
    return top, bottom


def _writes(table: str) -> str:
    """Write ``table``'s complement: entry i ends i + 1 cells below the pointer."""
    return ">".join(table[::-1].translate(_COMPLEMENT)) + ">"


def _sweep(below: int, above: int, kept: int = 1) -> str:
    """Clear around the cells read, and come back to the pointer.

    The pointer's cell and the ``above`` over it, and the ``below`` under the
    ``kept`` beneath it: those, the ones read, stay.
    """
    return (
        "0"
        + ">0" * above
        + "<" * above
        + "<" * (kept + 1)
        + "0<" * below
        + ">" * (below + kept + 1)
    )


def _drawn(weights: Sequence[int], table: str, *, clear: bool = True) -> TemplateLayout:
    """Write ``table`` ahead of a detour an input, and read the cell they reach.

    The table lies on cells 0 to T - 1 and the cell read on one of them; the
    sweep clears the T - 1 under it, and over it the one the last detour set or,
    without ``clear``, every cell up to T + 1 and a negative weight's climb.
    """
    top, bottom = _reads(weights, clear=clear)
    writes = _writes(table)
    over = max([-w for w in weights if w < 0], default=0)
    sweep = _sweep(len(table) - 1, 1 if clear else len(table) + over)
    top.append(sweep)
    bottom.append(" " * len(sweep))
    # Row 1 runs leftward from the right end, where the start's 1 sends the counter:
    # the writes, the reversed detours, the sweep and the corner.
    path = [writes, *top, CORNER]
    low = " " * len(writes) + "".join(bottom) + CORNER_LOW
    rotated = (part[::-1] if isinstance(part, str) else part for part in path[::-1])
    return layout_fragments((low[:0:-1] + "1", "\n", *rotated))


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest of the layouts, the shortest of those as square."""

    def score(layout: TemplateLayout) -> tuple[int, int]:
        rows = layout.source.split("\n")
        return rendered_side(max(map(len, rows)), len(rows)), len(layout.source)

    return min([request.template_source(), *_filled_layouts(request.table)], key=score)
