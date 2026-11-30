"""Execution and workspace bounds for the default diagram."""

from esolangs.languages.thisthat._topology import _char
from esolangs.languages.thisthat._transition import _Step
from esolangs.languages.thisthat.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Mark the constant glyph layout."""
    constant = (
        "◧" not in program
        and program.count("□") + program.count("■") == 1
        and program.count("◇") == n + 1
    )
    return {"C": int(constant)}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Price all reachable single-pointer routes and the fully loaded tape."""
    machine = _Machine(program.splitlines(), ScriptedIO(""))
    pending = list(machine.state[0])
    seen = set()
    peak = 0
    while pending:
        pointer = pending.pop()
        if pointer in seen:
            continue
        seen.add(pointer)
        coordinate_bits = sum(
            max(1, axis.bit_length())
            for point in (pointer.position, pointer.previous)
            if point is not None
            for axis in point
        )
        peak = max(
            peak,
            coordinate_bits
            + 8 * len(pointer.channel)
            + 1
            + int(pointer.value is not None),
        )
        # Loader bits only fill the tape. At each head pop either value
        # is feasible, since every decision consumes a fresh input bit.
        pop = _char(machine.grid, pointer.position) == "◧"
        for bit in (0, 1) if pop else (0,):
            step = _Step(
                machine.grid,
                {(0, 0): bit} if pop else {},
                0,
                (48,),
                (),
                set_ended=False,
            )
            step.advance(pointer)
            assert len(step.following) <= 1
            pending.extend(step.following)
    # Every row reaches the full tape before the first pop. Its keys
    # are (index, 0) and the bit values all use one bit.
    return {"P": peak, "K": program.count("◨")}
