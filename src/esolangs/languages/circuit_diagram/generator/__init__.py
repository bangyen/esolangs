"""Circuit Diagram Boolean program generator: a tree of gates or a lookup.

The base is a shared tree of gates (:mod:`.tree`). Tables it draws larger
ship as a lookup built from functions (:mod:`.folded_table`), one wire
carrying the table and each pair of inputs leaving a quarter of it, or, where
few weighted sums of the inputs decide them, add those up (:mod:`.summed`),
or, where few states do, walk a machine (:mod:`.walked`).

Each of ``n`` inputs arrives on its own line as a ``-`` input port (not one
``-n-`` multi-wire, which would need a ``<`` splitter tree back to rails).
The answer prints through ``:``. Constants use native ``(``/``)`` sources
after isolated input ports.

A width takes the least area that fits, else the narrowest drawing; a
balanced layout also tries wider lookups.

Size:
    One pass over the table. A lookup approaches 0.41 cells per entry beside
    O(n) rows of definitions; n=8 and: 209 chars, n=10 parity: 240 chars,
    n=10 random 1847: 1,583 chars, n=12 random 1847: 3,612 chars.
    Constants use 3(n+1) cells and 2n+3 chars, 4n below three inputs; n=8
    zero: 19 chars.

Decisions:
    Signed weights compare two six-bit numbers in 2,070 cells
    ([ablations.signed_sums]).  A walk finds three 1s in a row among eight
    inputs in 910 ([ablations.state_walk]).
"""

from collections.abc import Sequence
from math import isqrt, prod

from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.circuit_diagram.generator.counted import Drawn
from esolangs.languages.circuit_diagram.generator.folded_table import (
    FoldedTable,
    folded_tables,
)
from esolangs.languages.circuit_diagram.generator.summed import SummedTable
from esolangs.languages.circuit_diagram.generator.tree import gate_tree
from esolangs.languages.circuit_diagram.generator.walked import walked
from esolangs.runtime._program import Program

__all__ = ["circuit_diagram"]


def _essential_table(truth_table: str, n: int) -> tuple[list[int], str]:
    """Return the essential inputs (input 0 for a constant) and the table over them."""
    used = essential_inputs(truth_table, n) or [0]
    return used, truth_table if len(used) == n else read_at(truth_table, used, n)


def _best(table: str, used: Sequence[int], inputs: int, width: int | None) -> str:
    """Return the drawing nearest ``width``, then of least area, then shortest."""
    drawings: list[FoldedTable | Drawn] = [*folded_tables(table, used, inputs)]
    summed = signed_sum(table, len(used)) if len(used) > 1 else None
    if summed is not None and len(summed.outputs) <= len(table) // 2:
        drawings.append(SummedTable(summed, used, inputs))
    if (walk := walked(table, used, inputs)) is not None:
        drawings.append(walk)

    def rank(area: int, columns: int) -> tuple[int, int]:
        return 0 if width is None else max(0, columns - width), area

    # Only the drawings tied for the lead are rendered.
    ranked = [(rank(prod(d.bounds()), d.bounds()[1]), d) for d in drawings]
    least = min((key for key, _ in ranked), default=None)
    found = [drawing.render() for key, drawing in ranked if key == least]
    # A tree too large to win is not drawn.
    ceiling = max((prod(d.bounds()) for d in drawings), default=None)
    if (tree := gate_tree(table, used, inputs, ceiling=ceiling)) is not None:
        found.append(tree)
    return min(found, key=lambda t: (rank(grid_area(t), grid_width(t)), len(t)))


def circuit_diagram(truth_table: str, width: int | None = None) -> str:
    """Return the default or width-constrained circuit."""
    inputs = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        # Input ports are loaded before sources; each isolated dash still reads.
        source = "(" if constant == "0" else ")"
        # The source can end the last port's row: 4n cells against 3(n+1),
        # smaller below three inputs.  A row needs its port, so no narrower.
        if inputs < 3 and (width is None or width >= 4):
            return "-\n" * (inputs - 1) + "-" + source + "-:"
        return "-\n" * inputs + source + "-:"
    used, projected = _essential_table(truth_table, inputs)
    return _best(projected, used, inputs, width)


def _balanced(truth_table: str) -> str:
    """Return the squarest of the default and lookups past their cheapest width."""
    default = circuit_diagram(truth_table)
    if constant_output(truth_table) is not None:
        return default
    inputs = _validate_truth_table(truth_table)
    used, projected = _essential_table(truth_table, inputs)
    side = isqrt(CELL_ASPECT * grid_area(default))
    lookups = [
        lookup.render()
        for room in (1, side, 5 * side // 4, 3 * side // 2, 2 * side)
        for lookup in folded_tables(projected, used, inputs, room=room)
    ]
    return min([default, *lookups], key=balance_score)


def circuit_diagram_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balanced(request.table)
    return circuit_diagram(request.table, request.width)
