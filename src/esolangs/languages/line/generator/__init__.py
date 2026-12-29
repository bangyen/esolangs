"""Line Boolean program generator: a drawn decision tree, raced by a drawn table.

The tree (:mod:`.tree`) reads an input on each test's stem.  From three inputs
the tape lookup (:mod:`.tape`) mostly wins: the inputs move the pointer, one
strand writes the table, a cell a row or two, and a loop scans back to the marked
cell.  Weights whose sum decides the table, of either sign, leave a cell a sum.
Each lookup is raced again with a run of its address inputs counted by doubling,
which spares the moves of their weights (:func:`.tape.doubling`,
[ablations.doubled_address]).  A lookup by place value is raced too as its zero
runs, walked by one count of the row, where its steps stay few (:func:`.tape.gaps`).
A state machine drawn once and looped over the inputs, held on the tape
(:mod:`.walk`), wins where few states answer: n=12 "two adjacent ones" 200,070
pixels (2026-12-26).

``balance=True`` races the same drawings by side, the lookups folded at growing
heights and the walk at a few.

Other drawings of the tree, one with equal subtrees joined, two tables looked up
in turn and other orders of the walk were retired 2026-12-24: beside the routes
kept, none saved 10% on two of the 12 benchmark tables or on random ones.

Size:
    Random grows linearly in T and narrow tables in n; n=8 random 1847:
    437,526 pixels, n=10 parity: 132,334 pixels, n=10 and: 132,334 pixels.
"""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.projection import (
    InputProjection,
    WeightedLookup,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest, TruthTable, project_inputs
from esolangs.raster import Raster, lazy_raster
from esolangs.raster._grey import GreyImage, GreyRows
from esolangs.runtime._program import Program

from .layout import Node
from .render import _UNIT, CanvasPlan, _check_unit
from .tape import (
    Tape,
    TooWideError,
    doubling,
    gaps,
    one_row,
    paired,
    squarer,
    tall,
    tape_graph,
    tape_plan,
)
from .tree import tree_graph, tree_plan
from .walk import state_walk

#: A plan, and the nodes it draws or the lookup they come from.
type _Drawing = tuple[CanvasPlan, Node | Tape]

#: Heights a balanced walk is tried at, in units: taller strands are fewer.  A
#: parity of two inputs behind three is 442, 401 and 421 pixels wide at these,
#: behind four 463, 435 and 411 (2026-12-26).
_TALLS = (0, 5, 6)


def tape_lookups(projection: InputProjection) -> Iterator[Tape]:
    """Yield the lookups by place value, then those by a sum that decides the table.

    Each is yielded again with a run of its address counted by doubling, after them all,
    and last the zero runs of the lookup by place value.
    """
    if len(projection.kept) > 1:
        weights = tuple(1 << i for i in reversed(range(len(projection.kept))))
        placed = WeightedLookup(weights, projection.table)
        found = [one_row(placed)]
        if two := paired(placed):
            found.append(two)
        found += map(one_row, signed_lookups(placed))
        yield from found
        yield from filter(None, map(doubling, found))
        if gap := gaps(placed):
            yield gap


def _area(drawing: _Drawing) -> int:
    return drawing[0].area


def _side(drawing: _Drawing) -> tuple[int, int]:
    """Order drawings by side, then area."""
    plan = drawing[0]
    return max(plan.width, plan.height), plan.area


def _smallest(projection: InputProjection, unit: int) -> _Drawing:
    """Return the drawing of least area."""
    root = tree_graph(projection)
    best: _Drawing = tree_plan(root, unit), root
    # The walk first: a lookup gives up where it is past the least so far.
    if walk := state_walk(projection, unit, _area(best)):
        best = min(best, walk, key=_area)
    for lookup in tape_lookups(projection):
        height = tall(lookup, unit)
        try:
            limit = _area(best) // height
            plan = tape_plan(lookup, projection, height, unit, limit)
        except TooWideError:
            continue
        best = min(best, (plan, lookup), key=_area)
    return best


def _squarest(projection: InputProjection, unit: int) -> _Drawing:
    """Return the drawing of least side."""
    root = tree_graph(projection)
    best = min(_smallest(projection, unit), (tree_plan(root, unit), root), key=_side)
    for lookup in tape_lookups(projection):
        for plan in squarer(lookup, projection, unit, _side(best)[0]):
            best = min(best, (plan, lookup), key=_side)
    for more in _TALLS:
        if walk := state_walk(projection, unit, _side(best)[0] ** 2, more):
            best = min(best, walk, key=_side)
    return best


def line(
    truth_table: str, *, scale: int = 1, unit: int = _UNIT, balance: bool = False
) -> Raster:
    """Return a Line raster enlarged by an integer pixel factor."""
    _check_unit(unit)
    projection = project_inputs(TruthTable(truth_table))
    plan, graph = (_squarest if balance else _smallest)(projection, unit)
    if isinstance(graph, Tape):
        graph = tape_graph(graph, projection)

    def scanlines() -> GreyRows:
        return tuple(map(bytes, plan().pixels))

    image = GreyImage((plan.width, plan.height), scanlines)
    return lazy_raster(image, graph).upscaled(scale)


def line_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return line(request.table, balance=request.balance)
