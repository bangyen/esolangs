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


def _axis_marks(depth: int, axis: int) -> set[int]:
    """Project full flat-tree endpoints to one axis, including NOT exits."""
    active = {(0, int(axis == 1))}
    marks: set[int] = set()
    for level in range(depth):
        split = level % 2 == axis
        children: set[tuple[int, int]] = set()
        for point, incoming in active:
            router = point + 2 * incoming
            marks.update((point, router))
            if level + 1 == depth:
                if split:
                    marks.add(router + 2)
            elif split:
                pitch = (4 if axis else 8) << ((depth - level - 1) // 2)
                span = pitch - 2
                children.update(((router - span, -1), (router + span, 1)))
            else:
                children.add((router, 0))
        active = children
    return marks


def _flat_area(n: int, depth: int) -> int:
    """Price an unpruned flat tree and its physical input loader."""
    columns = _axis_marks(depth, 0)
    rows = _axis_marks(depth, 1)
    left = min(columns)
    start = min(left, -2 * (n + depth) - 2)
    columns.update(range(start, start + 2 * (n + depth) + 1, 2))
    # Marks are even. Each gap between them is one homogeneous transit
    # strip after coalescing. The loader adds one row mark above the tree.
    return (2 * len(columns) - 1) * (2 * len(rows) + 1)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """The full mixed-pair tree attains the compacted flat envelope."""
    # Pruning removes endpoint marks. If that shifts the loader right,
    # it loses at least as many old left marks as it gains at the right.
    # The shared route can only reduce the area.
    return {"A": max(2 * n + 5, *(_flat_area(n, depth) for depth in range(1, n + 1)))}
