"""Execution and workspace bounds for generated diagrams."""

from esolangs.languages.circuit_diagram.interpreter import _parse_topology
from esolangs.languages.circuit_diagram.interpreter._parse import (
    _CLOCK,
    _ONE,
    _ZERO,
)


# Atomic muxes use three slots instead of six (four with a root NOT);
# prefix definitions are not outer-machine state. Primitive copied pools
# retain their geometry and slots. Balanced pools admit atomic leaves only
# when their expanded primitive count stays <= T+n. Latches never clear: 3T - 6 + n flat
# slots, 6T - 10 + n under the
# H-layout. Same-state pulses are an antichain: T/2 + n flat, T + n after.
def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Identify the direct port route with no intermediate pool."""
    return {"C": int(program in ("-\n" * n + "(-:", "-\n" * n + ")-:"))}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count generations through the first quiet generation."""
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
    # Gate results, including zero and atomic mux results, always drive
    # their outputs. XOR merges retain the event even when all bits cancel.
    while frontier:
        active = set()
        for wire in frontier:
            for gate, slot in topology.consumers[wire]:
                if (gate, slot) not in latched:
                    latched.add((gate, slot))
                    missing[gate] -= 1
                active.add(gate)
        frontier = {
            index[id(wiring)]
            for gate in active
            if missing[gate] == 0
            for wiring in topology.gates[gate].outputs
        }
        generations += 1
    return {"G": generations}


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
