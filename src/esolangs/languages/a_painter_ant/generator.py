"""A Painter Ant Boolean generator: a scan of the answers in the source.

The scan holds the index in the ant's coordinate, one column per row, and
reads it in one ``w`` a row and a letter a row of a one.  Where shorter, the
folded scan (folded.py) spreads the index over rows and columns, raced at every
count of level inputs, and spends a letter only on the rows of ones, its last
pass walking the ants into the walls.  The scan also takes a sum of the inputs
that decides the table, by weights of either sign, for the row.  Constant
tables restore each input to one white origin, then leave it black or white.

Every route ends a pass on one cell Q, white for a one, with the same grid and
box on every row: each input's gadget erases what it paints, the ant walks the
box every row reaches, and a gather takes both answers' resting cells to Q.
Then a tour (:func:`_finished`) erases every other white cell and walks to the
corners of n's box, so the dump is n's box, blank but for Q (docs/limitations.md
"Two final outputs"; ``[answer_shape] dumps_extent``).  n's box is the folded
scan's with every input weighted (:func:`_frame`); a route whose box leaves it
is not raced.  Every pass then starts blank but for Q, which it erases.

Size:
    O(T) characters; the tour O(sqrt T): every program walks n's box.
    n=10 parity: 599 chars. n=10 and: 587 chars.

Decisions:
    The ant counts through every row, so no subtree folds or is shared.
    The page's ``p`` erases, so a pass can paint and clear; the final grid
    holds only what every row paints, and Q.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    input_weights,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.folded import gathered

__all__ = ["a_painter_ant"]

_INPUT = InputSlot(1, PAIR)


def a_painter_ant(truth_table: str) -> str:
    """Build an A Painter Ant template: one run per input, its weight a walk."""
    return _program(truth_table).source


def _program(truth_table: str) -> TemplateLayout:
    """Build the shortest route that fits n's box, finished blank but for Q."""
    n = _validate_truth_table(truth_table)
    # Every input weighted, n's own route: its box is n's.
    reference = _reference(input_weights(truth_table, n, essential=list(range(n))), n)
    frame = _frame(reference)
    programs: list[list[TemplateToken] | None] = []
    if (bit := constant_output(truth_table)) is not None:
        # n enters black north; N stays put. S returns to the white origin
        # in both cases, so the next setter sees the same two neighbours.
        end = "p" if bit == "0" else ""
        programs.append(["PnS", *((_INPUT, "S") * n), end])
    lookup = input_weights(truth_table, n)
    live = sum(map(bool, lookup.weights))
    programs += [_folded_scan(lookup, k) for k in range(2, live)]
    programs += [
        _scan(index.outputs, index.weights, index.low) for index in _indexes(lookup)
    ]
    programs.append(reference)
    finished = (_finished(p, frame) for p in programs if p is not None)
    return layout_fragments(min((p for p in finished if p is not None), key=_size))


def _levels(n: int) -> int:
    """The level inputs of n's box, its folded scan with every input weighted."""
    return max(2, (n - 1) // 2)


def _reference(lookup: WeightedLookup, n: int) -> list[TemplateToken]:
    """The route whose box is n's: the folded scan at ``_levels``, or the scan."""
    return _folded_scan(lookup, _levels(n)) or _scan(lookup.table, lookup.weights)


type _Frame = tuple[int, int, int, int]


def _frame(reference: list[TemplateToken]) -> _Frame:
    """N's box about Q, the reference route's: west, east, north, south (y south).

    The folded scan's walls climb 6 * 2**k - 4 rows from Q, 2 below, and its
    columns reach 2**(n - k) west and one more east; the scan's lane, below
    four inputs, runs from 1 west to 2**n + 2 east over two rows.
    ``dumps_extent`` states it.
    """
    _, visited, _ = _pass(reference)
    xs = [x for x, _ in visited]
    ys = [y for _, y in visited]
    return min(xs), max(xs), min(ys), max(ys)


def _finished(parts: list[TemplateToken], frame: _Frame) -> list[TemplateToken] | None:
    """End ``parts`` on Q with every other cell black and n's box walked, or None.

    One pass from the blank start (every pass starts so, Q erased) gives the
    cells it leaves white and its box, the same on every row; past its gather
    a tour erases each white but Q, walks to the box's corners, and steps onto
    Q by a pair that enters it whatever its colour.  None if the pass leaves
    the box or does not end on Q.
    """
    grid, visited, end = _pass(parts)
    west, east, north, south = frame
    xs = [x for x, _ in visited]
    ys = [y for _, y in visited]
    if end != (0, 0) or min(xs) < west or max(xs) > east:
        return None
    if min(ys) < north or max(ys) > south:
        return None
    whites = sorted(cell for cell, colour in grid.items() if colour and cell != end)
    targets = [*whites]
    if min(xs) > west or min(ys) > north:
        targets.append((west, north))
    if max(xs) < east or max(ys) < south:
        targets.append((east, south))
    return [*parts, _tour(grid, targets)]


def _pass(
    parts: list[TemplateToken],
) -> tuple[dict[tuple[int, int], int], set[tuple[int, int]], tuple[int, int]]:
    """Run one pass from the blank start, every input 0: grid, visited cells, end."""
    zero = _INPUT.pair[0] if _INPUT.pair else ""
    source = "".join(zero if isinstance(p, InputSlot) else p for p in parts)
    grid: dict[tuple[int, int], int] = {}
    x = y = 0
    visited = {(0, 0)}
    for command in source:
        if command in "pP":
            grid[(x, y)] = int(command == "P")
            continue
        dx, dy = _STEP[command.lower()]
        if grid.get((x + dx, y + dy), 0) == int(command.isupper()):
            x, y = x + dx, y + dy
            visited.add((x, y))
    return grid, visited, (x, y)


_STEP = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}
_HEADING = {step: heading for heading, step in _STEP.items()}


def _tour(grid: dict[tuple[int, int], int], targets: list[tuple[int, int]]) -> str:
    """Visit ``targets`` from Q, erasing each white, and step back onto Q.

    Nearest first; a leg goes along x then y, or y then x where that would
    cross Q, whose colour is the answer.  Every other cell's colour is known,
    so each step's letter is the case that moves.  The last step enters Q from
    the east by ``wW``: one of the two moves, and the cell west of Q is black.
    """
    grid = dict(grid)
    out: list[str] = []
    here = (0, 0)
    left = list(targets)

    def walk(to: tuple[int, int]) -> None:
        nonlocal here
        paths = (_legs(here, to, x_first=True), _legs(here, to, x_first=False))
        path = next((p for p in paths if (0, 0) not in p), None)
        if path is None:  # both on Q's row or column, Q between: step round it
            aside = (here[0], here[1] + 1) if here[0] else (here[0] + 1, here[1])
            path = [aside, *_legs(aside, to, x_first=here[0] != 0)]
        for cell in path:
            step = (cell[0] - here[0], cell[1] - here[1])
            letter = _HEADING[step]
            out.append(letter.upper() if grid.get(cell, 0) else letter)
            here = cell

    while left:
        target = min(left, key=lambda c: abs(c[0] - here[0]) + abs(c[1] - here[1]))
        left.remove(target)
        walk(target)
        if grid.get(target, 0):
            grid[target] = 0
            out.append("p")
    walk((1, 0))
    out.append("wW")
    return "".join(out)


def _legs(
    start: tuple[int, int], end: tuple[int, int], *, x_first: bool
) -> list[tuple[int, int]]:
    """The cells after ``start`` on an L path to ``end``."""
    (x, y), (tx, ty) = start, end
    cells = []
    for axis in "xy" if x_first else "yx":
        while axis == "x" and x != tx:
            x += 1 if tx > x else -1
            cells.append((x, y))
        while axis == "y" and y != ty:
            y += 1 if ty > y else -1
            cells.append((x, y))
    return cells


def _folded_scan(lookup: WeightedLookup, k: int) -> list[TemplateToken] | None:
    """Lay the folded scan out with ``k`` level inputs."""
    return gathered(*lookup, _INPUT, k)


def _size(parts: Sequence[TemplateToken]) -> int:
    return sum(map(len, parts))


def _indexes(lookup: WeightedLookup) -> Iterator[SignedSum]:
    """Yield the row number and a sum of the inputs that decides the table."""
    yield SignedSum(lookup.weights, 0, lookup.table)
    if (found := _signed(lookup)) is not None:
        yield found


def _signed(lookup: WeightedLookup) -> SignedSum | None:
    """Weigh the live inputs, an ignored one 0, or None without fewer sums than rows."""
    live = [at for at, weight in enumerate(lookup.weights) if weight]
    if (found := signed_sum(lookup.table, len(live), negative=True)) is None:
        return None
    weights = [0] * len(lookup.weights)
    for at, weight in zip(live, found.weights, strict=True):
        weights[at] = weight
    return SignedSum(tuple(weights), found.low, found.outputs)


def _scan(table: str, weights: Sequence[int], low: int = 0) -> list[TemplateToken]:
    """Keep the sum in the ant's column, then walk it past one white cell A.

    The pass starts on Q (0,0), whose colour is the last answer, and erases
    it.  Whites at (1,0) (A), (-1,0) and (-1,1) are painted by paired moves
    (``wW`` ...), which step once whatever the colour, so each pass repaints the
    same cells.  Row 1 is the lane: the ant walks to the start, ``2 + P`` for
    P the positive weights, or past it to the far column a negative weight
    reaches and back, so the box is the same on every row.  Each input is a gadget
    (:func:`_step`) that leaves no paint and moves the ant west by its weight
    on a one.  The ant then walks west to the wall at (-1,1); a letter ``N``
    after the step that brings the ant under A lifts it onto A when its sum
    answers 1, and it walks on in row 0 to the wall at (-1,0).  ``eNPw`` takes
    both resting cells to Q, white for a one.
    """
    start = 2 + sum(weight for weight in weights if weight > 0)
    far = negative = 0
    for weight in weights:
        far = max(far, negative + (1 if weight > 0 else -weight))
        negative -= min(weight, 0)
    far += start
    # The first input's gadget steps east once on every row if its weight is
    # above 0; the walk goes only further.
    reach = start + (weights[0] > 0)
    walk = "e" * (far - 1) + "w" * (far - start) if far > reach else "e" * (start - 1)
    out: list[TemplateToken] = ["pwWPsSPeneEPs" + walk]
    for weight in weights:
        out += _step(weight)
    end = start - low

    def one(x: int) -> bool:
        at = start - x - low
        return 0 <= at < len(table) and table[at] == "1"

    letters = "".join("w" + "N" * one(x + 1) for x in range(1, end))
    out.append(letters + "weNPw")
    return out


def _step(weight: int) -> list[TemplateToken]:
    """One input on the lane, its paint erased: a one moves ``weight`` west.

    A zero climbs; ``p`` clears a one's start, so after ``S`` and a step the
    zero alone is blocked by its own start and the one walks; the zero steps
    back and clears it.  Weight 0 only climbs and returns.
    """
    if weight > 0:
        return ["P", _INPUT, "pSe" + "w" * (weight + 1) + "Wp"]
    if weight < 0:
        return ["P", _INPUT, "pSw" + "e" * (1 - weight) + "Ep"]
    return ["P", _INPUT, "Sp"]


def a_painter_ant_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _program(request.table)
