"""A state machine walked by one drawn loop (:mod:`esolangs.generation.machine`).

Cell 0 counts the inputs left, cell 1 takes the bit.  Each state is drawn once:
move to the count, stop on zero with the state's answer, else count down, read,
and jump on the bit.  Height holds the bodies and a row per jump, width a block
per state: no term grows with ``2^n``.
"""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at

from .layout import Node, chain
from .render import Canvas, _arrowhead, _tip
from .shared import CanvasPlan
from .small_tree import _MARGIN
from .tape import _CLEAR, _DOWN, Stroke, _draw, _last, _straight

#: More states than this never beat the drawn tables (20 states: 0.3 of them).
_STATES = 48


def _owners(found: Machine) -> dict[int, tuple[int, int]]:
    """Return the arm whose stroke draws each state but the start, a fixpoint."""
    owners: dict[int, tuple[int, int]] = {}
    states = range(len(found.answers))
    for _ in states:
        for state in states:
            if state != found.start and state not in owners:
                continue
            for bit in (0, 1):
                to = found.moves[bit][state]
                if to is not None and to != found.start:
                    owners.setdefault(to, (state, bit))
    return owners


def _framed(strokes: list[Stroke], unit: int) -> CanvasPlan:
    """Plan ``strokes`` with the arrowhead at ``(0, 0)`` facing down."""
    tip = _tip(unit)
    rows = [y for stroke in strokes for y, _ in stroke]
    columns = [x for stroke in strokes for _, x in stroke]
    top = _MARGIN - min(-tip, *rows)
    left = _MARGIN - min(-tip, *columns)
    width = max(columns) + left + _MARGIN + 1
    height = max(rows) + top + _MARGIN + 1

    def rasterize() -> Canvas:
        canvas = Canvas(width, height)
        for stroke in strokes:
            canvas.line([(x + left, y + top) for y, x in stroke])
        _arrowhead(canvas, top, left, _DOWN, unit)
        return canvas

    return CanvasPlan(rasterize, width, height)


def walk_plan(
    found: Machine, lead: int, passes: int, trail: int, unit: int
) -> tuple[Node, CanvasPlan]:
    """Plan and build the walk of ``passes`` inputs between the ignored ones."""
    straight = _straight(unit)
    arm = unit + _CLEAR
    pitch = max(_CLEAR, 2 * unit // 5)
    # A join's diagonal ends half a row off every row: two rows' length ended
    # on a crossing row's leg, which the merge search took for its target.
    slant = (straight + pitch // 2) // pitch * pitch + pitch // 2
    slant += pitch if slant < straight else 0
    owners = _owners(found)
    states = [found.start, *sorted(owners)]
    # A block: the riser, the answer leaf, the test stem, the two jumps.
    # `+o` reaches two units left of its column.
    lane = 2 * unit + _CLEAR
    # A jump's last column is two readable legs short of the next riser.
    block = lane + 3 * arm + unit + slant + straight + _CLEAR
    riser = {state: at * block for at, state in enumerate(states)}
    entries = {state: Node("<") for state in states}
    strokes: list[Stroke] = []
    jumps: dict[tuple[int, int], Stroke] = {}
    bodies: dict[int, Stroke] = {}
    foot = 0
    for state in states:
        leaf = riser[state] + lane
        stem = leaf + arm
        body = _draw([("<", 1)], (0, stem), _DOWN, unit)
        fork = body[-1][0]
        strokes.append(body)
        bodies[state] = body

        ignored = [(">", 1), *[("i", 1)] * trail, ("<", 1)] if trail else []
        plus = [("+", 1)] if found.answers[state] else []
        tail = [*ignored, *plus, ("o", 1)]
        answered = _draw(tail, (fork, leaf), _DOWN, unit)
        strokes.append([(fork, stem), *answered])
        counted = _draw([("-", 1), (">", 1), ("i", 1)], (fork, stem + arm), _DOWN, unit)
        low, middle = counted[-1]
        strokes.append([(fork, stem), *counted])

        test = Node("?")
        for bit in (0, 1):
            column = middle + (2 * bit - 1) * arm
            path = [(low, middle), (low, column), (low + straight, column)]
            strokes.append(path)
            to = found.moves[bit][state]
            child = Node("") if to is None else entries[to]
            if bit:
                test.nonzero = child
            else:
                test.zero = child
            if to is not None:
                jumps[state, bit] = path
        read = chain("-", ">", "i")
        _last(read).next = test
        entries[state].next = Node(
            "?", zero=chain(*(op for op, _ in tail)), nonzero=read
        )
        # A leaf that drains can reach below the jumps: rows start past both.
        foot = max(foot, low + arm, answered[-1][0] + straight)

    # Rows: first the jumps that join a riser, then those that draw one.
    row = foot
    drawn = set(owners.values())
    for key in sorted(jumps):
        if key in drawn:
            continue
        path = jumps[key]
        column = path[-1][1]
        to = riser[found.moves[key[1]][key[0]]]  # type: ignore[index]
        side = slant if column > to else -slant
        path[-1:] = [(row, column), (row, to + side), (row + slant, to)]
        row += pitch
    # A landing is a merge only with a readable leg of the riser below it.
    row += slant + straight + _CLEAR - pitch
    for state, key in sorted(owners.items()):
        path = jumps[key]
        column = path[-1][1]
        path[-1:] = [(row, column), (row, riser[state]), (0, riser[state])]
        path += bodies[state]
        row += pitch

    # The start: read the leading ignored inputs, set the count, rise into it.
    left = -(unit + 2 * _CLEAR)
    reads = [(">", 1), *[("i", 1)] * lead, ("<", 1)] if lead else []
    tokens = [*reads, ("+", passes), (">", 1)]
    setup = _draw(tokens, (0, 0), _DOWN, unit)
    # Only `+` drifts, to the left, so the arrowhead's column is the rightmost.
    setup = [(y, x + left) for y, x in setup]
    bottom = max(row, setup[-1][0] + straight)
    body = bodies[found.start]
    setup += [(bottom, setup[-1][1]), (bottom, 0), (0, 0), *body]
    strokes.append(setup)

    head = chain(*"".join(op * times for op, times in tokens))
    _last(head).next = entries[found.start]
    shifted = [[(y, x - left) for y, x in stroke] for stroke in strokes]
    return head, _framed(shifted, unit)


def walk_plans(
    table: str, n: int, unit: int, beat: int
) -> Iterator[tuple[CanvasPlan, Node]]:
    """Plan the walk over every input, and over the span that matters.

    ``beat`` is the area to be under; it caps the states looked for.
    """
    used = essential_inputs(table, n)
    if not used:
        return
    # A state is over 8 units wide and the drawing over 12 tall.
    states = min(_STATES, beat // (96 * unit * unit))
    if not states:
        return
    spans = [(0, n, 0)]
    if (used[0], used[-1] + 1) != (0, n):
        spans.append((used[0], used[-1] + 1 - used[0], n - used[-1] - 1))
    for lead, passes, trail in spans:
        cut = (
            table
            if passes == n
            else read_at(table, list(range(lead, lead + passes)), n)
        )
        if found := machine(cut, states):
            node, plan = walk_plan(found, lead, passes, trail, unit)
            yield plan, node
