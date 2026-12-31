r"""B-tapemark Boolean program generator: a lookup both readings run alike.

The page leaves open whose marker steps after a swap (``swap_marker``), so
every program answers under both: its swaps swap straight back but the last,
which lands on a detour that undoes the other reading's step (:mod:`.lockstep`).
The table stays on the program grid, a cell a row, and the second grid's pipes
move the program grid's marker to the row's cell.
Constants read every input and print a literal; they never swap.

Size:
    O(T) cells, the table's T and O(sqrt T) for the stages.
    Constants: 2n + 2 cells in one row.
    n=8 and: 1,382 chars; n=10 parity: 1,769 chars; n=10 random 1847: 6,507 chars;
    n=14 random 1847: 36,170 chars; n=16 random 1847: 105,817 chars
"""

from __future__ import annotations

from esolangs.generation.grid import grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights, readings, symmetric_lookup
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.b_tapemark import lockstep
from esolangs.runtime._program import Program


def _constant(answer: str, n: int, width: int | None) -> str:
    """Read each input into a fresh mark and print ``answer``."""
    row = ">" + "-|" * (n - 1) + "-" + answer + "!"
    if width is None or len(row) <= width:
        return row
    # The final mirror turns right, so the digit prints rather than compares.
    return "v\n" + "-\n|\n" * (n - 1) + "-\n\\" + answer + "!"


def b_tapemark(
    truth_table: str, width: int | None = None, *, balance: bool = False
) -> str:
    """Build a B-tapemark program computing ``truth_table`` under both readings.

    The least by area ships: of those that fit a ``width``, if any does, else
    the narrowest; with ``balance`` the squarest.
    """
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        return _constant(answer, n, width)
    lookups = [
        input_weights(truth_table, n, essential=used)
        for used in readings(truth_table, n)
    ]
    if counted := symmetric_lookup(lookups[0]):
        lookups.append(counted)
    candidates = [
        layout for lookup in lookups for layout in lockstep.layouts(lookup, width)
    ]
    if width is not None:
        fits = [grid for grid in candidates if grid_width(grid) <= width]
        candidates = fits or [min(candidates, key=grid_width)]
    return min(candidates, key=balance_score if balance else grid_rank)


def b_tapemark_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface.

    ``swap_marker`` is not read: the program is the same under either reading.
    """
    return b_tapemark(
        request.table,
        None if request.balance else request.width,
        balance=request.balance,
    )
