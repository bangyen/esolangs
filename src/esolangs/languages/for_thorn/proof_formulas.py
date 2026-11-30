"""Exact command counts for generated Forþ scope dispatch."""

from esolangs.languages.for_thorn.interpreter import _advance, _Machine, _State
from esolangs.runtime.io import IO


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Price the longest scope path after the fixed setup and reads."""
    if program.startswith(",;"):
        return {"E": len(program) + 1}

    setup, _separator, reads = program.partition(",")
    machine = _Machine(setup, IO(), track_ancestors=False)
    state = _State(machine.stack, machine.table, machine.frames, error=False)
    steps = 0
    while state.frames and state.frames[-1].pc < len(setup):
        state = _advance(state)
        steps += 1

    scopes = state.table
    costs: dict[int, int] = {}
    # A dispatch descends one level. A shared scope jumps backward within
    # its own level without consuming a bit. Both child choices are feasible.
    for key in sorted(scopes, key=lambda key: (-(key + 1).bit_length(), key)):
        body = scopes[key]
        cost = len(body)
        if body == "2*1++:;":
            cost += max(costs[2 * key + 1], costs[2 * key + 2])
        elif body.endswith("-:;"):
            distance = 0
            for digit in body[:-3].split("F*"):
                distance = 15 * distance + int(digit[0], 16)
            cost += costs[key - distance]
        costs[key] = cost

    # The first comma was outside the suffix. One final step retires the
    # completed top-level frame after its output command.
    return {"E": steps + len(reads) + max(costs[1], costs[2]) + 2}
