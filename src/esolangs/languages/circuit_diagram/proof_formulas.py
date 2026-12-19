"""Execution and workspace bounds for generated diagrams."""

from esolangs.languages.circuit_diagram.interpreter import _parse_topology
from esolangs.languages.circuit_diagram.interpreter._parse import (
    _CLOCK,
    _ONE,
    _ZERO,
)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """G: generations through the first quiet one."""
    return {"G": _schedule(program)[0]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: the widest generation's signals, every latch, and the stop flag.

    A latch never clears, so all of them are held at the end.  The widest
    generation also holds every latch set before it, so the sum counts the
    two peaks the measure adds.
    """
    _, signals, latches = _schedule(program)
    return {"W": signals + latches + 1}


def _schedule(program: str) -> tuple[int, int, int]:
    """Generations, the most signal bits in one, and the bits latched.

    Gate results, zero and atomic mux results included, always drive their
    outputs, and an XOR merge retains the event even when its bits cancel:
    which wires carry an event never depends on the inputs.
    """
    topology = _parse_topology(tuple(program.splitlines()))
    index = topology.wire_index
    # The source and port events are present before the first generation.
    frontier = {
        index[id(gate.outputs[0])]
        for gate in topology.gates
        if gate.kind in (_ZERO, _ONE, _CLOCK)
    }
    for row, line in enumerate(topology.grid.rows):
        stripped = line.lstrip()
        if stripped.startswith("-"):
            frontier.add(index[id(topology.by_cell[row, len(line) - len(stripped)])])

    missing = [len(gate.inputs) for gate in topology.gates]
    latched: set[tuple[int, int]] = set()
    generations = 1
    signals = held = 0
    while frontier:
        signals = max(signals, sum(topology.wirings[wire].width for wire in frontier))
        active = set()
        for wire in frontier:
            for gate, slot in topology.consumers[wire]:
                if (gate, slot) not in latched:
                    latched.add((gate, slot))
                    held += topology.wirings[wire].width
                    missing[gate] -= 1
                active.add(gate)
        frontier = {
            index[id(wiring)]
            for gate in active
            if missing[gate] == 0
            for wiring in topology.gates[gate].outputs
        }
        generations += 1
    return generations, signals, held


def pool_side(n: int) -> int:
    """Return the full-support H-tree side including its physical port margin."""
    atom = 7 if n % 2 else 8
    coefficient = 768 if n % 2 else 1176
    return (coefficient << ((n - atom) // 2)) - 8 * n - 64


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the default bounding rectangle, counting rows times maximum width."""
    if n <= 3:
        return {"F": (6, 345, 1924)[n - 1]}

    def rectangle(row_bits: int) -> int:
        rows = 1 << row_bits
        columns = 1 << (n - row_bits)
        return (2 * n + 4 * (rows + columns) + 5) * (9 * n + 5 * columns + 9)

    row_bits = (n + 1) // 2
    return {"F": min(rectangle(row_bits), rectangle(row_bits + 1))}
