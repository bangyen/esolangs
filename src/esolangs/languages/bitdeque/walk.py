"""Walk a state machine over the inputs, a lane of commands a state.

The load injects a 1 before each input, so the deque's tail, which an empty one
pops as 0, holds them in order; a ``POP`` and a ``PUSH`` of the first 1 set the
register back to 1 after each.  A lane pops that: a 0 goes to the lane's answer,
and after a 1 it pops the input and goes to the next state's lane.  Every
lane opens with a pop, so one falls into the lane under it.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine, copied
from esolangs.generation.template import TemplateToken
from esolangs.languages.bitdeque.frame import loaded


def walk(found: Machine, n: int) -> list[TemplateToken]:
    """Return the load, a lane a state, the start first, and the two answers."""
    rest = [state for state in range(len(found.answers)) if state != found.start]
    load: list[TemplateToken] = ["INVERT"]
    for position in range(n):
        load.append("INJECT")
        # The lanes open with a pop, so the last input needs no 1 after it.
        load += loaded(1 + len(load), restore=position < n - 1, kept=True)
    return [*load, *_lanes(found, [found.start, *rest], 1 + len(load))]


def _lanes(found: Machine, order: list[int], at: int) -> list[str]:
    """Return the lanes in ``order`` and the two answers, from command ``at``."""
    lanes: list[list[str | tuple[str, int]]] = []
    moves = copied(found)
    for state, after in zip(order, [*order[1:], -1], strict=True):
        zero, one = moves[state]
        answer = ("answer", int(bool(found.answers[state])))
        lane: list[str | tuple[str, int]] = ["POP", "INVERT", answer]
        if zero is not None and one is not None:
            # The register holds the input.
            if zero == one == after:
                lane.append("POP")
            elif one == after:
                lane += ["POP", "INVERT", ("lane", zero)]
            else:
                lane += ["POP", ("lane", one)]
                lane += [] if zero == after else ["INVERT", ("lane", zero)]
        lanes.append(lane)
    starts = {}
    for state, lane in zip(order, lanes, strict=True):
        starts["lane", state] = at
        at += len(lane)
    # Both come with a 1 in the register, the 0 clearing it, and run off the
    # end: the halt the page states.
    starts["answer", 0], starts["answer", 1] = at, at + 1
    body = [
        part if isinstance(part, str) else f"GOTO {starts[part]}"
        for lane in lanes
        for part in lane
    ]
    return [*body, "INVERT", "INJECT"]
