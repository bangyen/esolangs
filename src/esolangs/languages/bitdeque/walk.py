"""Walk a state machine over the inputs, a lane of commands a state.

The load leaves a 1 before each input on the deque, whose head an empty one
pops as 0.  A lane pops that: a 0 goes to the lane's answer, and after a 1 it
pops the input, stored complemented, and goes to the next state's lane.  Every
lane opens with a pop, so one falls into the lane under it.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateToken


def walk(found: Machine, n: int, setter: InputSlot) -> list[TemplateToken]:
    """Return the load, a lane a state, the start first, and the two answers."""
    rest = [state for state in range(len(found.answers)) if state != found.start]
    # A setter is two commands.
    body = _lanes(found, [found.start, *rest], 4 * n + 1)
    marked: list[TemplateToken] = ["INVERT", "PUSH", setter]
    return [*(marked * n), *body]


def _lanes(found: Machine, order: list[int], at: int) -> list[str]:
    """Return the lanes in ``order`` and the two answers, from command ``at``."""
    lanes: list[list[str | tuple[str, int]]] = []
    for state, after in zip(order, [*order[1:], -1], strict=True):
        zero, one = (half[state] for half in found.moves)
        zero, one = one if zero is None else zero, zero if one is None else one
        answer = ("answer", int(bool(found.answers[state])))
        lane: list[str | tuple[str, int]] = ["EJECT", "INVERT", answer]
        if zero is not None and one is not None:
            # The register holds the input's complement.
            if zero == one == after:
                lane.append("EJECT")
            elif zero == after:
                lane += ["EJECT", "INVERT", ("lane", one)]
            else:
                lane += ["EJECT", ("lane", zero)]
                lane += [] if one == after else ["INVERT", ("lane", one)]
        lanes.append(lane)
    starts = {}
    for state, lane in zip(order, lanes, strict=True):
        starts["lane", state] = at
        at += len(lane)
    # Both come with a 1 in the register; the second runs off the end.
    starts["answer", 1], starts["answer", 0] = at, at + 2
    end = at + 4
    body = [
        part if isinstance(part, str) else f"GOTO {starts[part]}"
        for lane in lanes
        for part in lane
    ]
    return [*body, "PUSH", f"GOTO {end}", "INVERT", "PUSH"]
