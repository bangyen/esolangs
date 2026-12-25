"""A state machine walked by one drawn loop (:mod:`esolangs.generation.machine`).

The inputs are read onto the tape first, each a bit plus 1.  Each state is drawn
once: move to the next cell, stop on a blank with the state's answer, else count
down and jump on the bit.  Height holds the bodies and a row per jump, width a
block per state and the reads, folded into strands: no term grows with ``2^n``.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import InputProjection

from .layout import Node, chain, follow
from .render import CanvasPlan
from .tape import _CLEAR, _DOWN, Band, Stroke, _draw, _straight, reads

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


def _load(projection: InputProjection) -> str:
    """Return the reads: each kept input a cell left of the last, and back.

    An ignored input lands where the next kept one goes, or, after the last, on
    the cell the walk starts from.
    """
    n, kept, _ = projection
    cells = "<".join("i" * times + "+" for times in reads(kept))
    return cells + ">" * len(kept) + "i" * (n - 1 - kept[-1])


def _walk(found: Machine, load: str, unit: int, tall: int) -> tuple[CanvasPlan, Node]:
    """Plan and build ``load``, then the walk, a cell left an input.

    ``tall`` units more height can fold the reads into fewer strands.
    """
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

        plus = [("+", 1)] if found.answers[state] else []
        tail = [*plus, ("o", 1)]
        answered = _draw(tail, (fork, leaf), _DOWN, unit)
        strokes.append([(fork, stem), *answered])
        counted = _draw([("-", 1)], (fork, stem + arm), _DOWN, unit)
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
        read = Node("-", next=test)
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

    row += tall * unit
    # The reads, then the start's riser and the rest right of them.
    band = Band(row, unit)
    band.flow([(op, 1) for op in load], down=True, end_down=True)
    column = band.column
    start = [(row, 0), (0, 0), *bodies[found.start]]
    shift = band.place([start, *strokes], column)
    band.ink([(row, column), (row, shift)])
    return band.plan(), follow(load, entries[found.start])


def state_walk(
    projection: InputProjection, unit: int, beat: int, tall: int = 0
) -> tuple[CanvasPlan, Node] | None:
    """Plan the walk through the kept inputs in order, or None past ``beat`` pixels.

    ``tall`` is in units past the least height.
    """
    # A state is over 8 units wide and the drawing over 12 tall.
    states = min(_STATES, beat // (96 * unit * unit))
    found = projection.kept and machine(projection.table, states)
    return _walk(found, _load(projection), unit, tall) if found else None
