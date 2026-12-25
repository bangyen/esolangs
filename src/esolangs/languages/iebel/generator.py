"""IEBEL Boolean generator: a shared decision diagram of jumps.

Registers 1 and 3 hold '1' and '0' (49 and 48), and each input is read into a
register of its own.  A node then jumps past its 1 side unless its input is
'1' (``2 1 Z``), and each distinct subtable is laid once: ``1 3 c`` compares 49
with 48, so it always jumps to where one already stands.  A leaf prints
register 1 or 3 and halts.  With all inputs held, the diagram may test them in
another order: two numbers' bits in step, n=12 a < b 1,941 -> 294 chars.

Where few states read the inputs one at a time, a block of lines a state
walks them (:func:`_walked`): n=12 two adjacent ones 415 -> 156 chars.

Size:
    O(T) characters: O(T/n) nodes, each jump naming a line in O(n) characters.
    n=4 parity: 113 chars; n=10 random 1847: 2,673 chars.  Constants: 8n+6
    through n=7, then 7n+13.
"""

from collections.abc import Callable, Sequence

from esolangs.generation.helpers import SubtreeDiagram, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Register 1 holds '1' (49), register 3 holds '0' (48).
_SETUP = ["1 49 0", "3 48 0"]
_LEAVES = [["3 1 -2", "0 0 -1"], ["1 3 -2", "0 0 -1"]]

#: The register a node tests, its 0 side and its 1 side.
type _Branch = tuple[int, int, int]


def iebel(truth_table: str) -> str:
    """Build an IEBEL program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        digit = 48 + int(bit)
        # Up to seven reads load the digit first, each into the register it is in.
        loaded = [*[f"0 {digit} -3"] * n, "0 1 -2"]
        last = [*["0 0 -3"] * n, f"1 {digit} 0", "1 2 -2"]
        return min("\n".join(loaded), "\n".join(last), key=len)
    inputs = essential_inputs(truth_table, n)
    programs = [
        _branched(SubtreeDiagram(read_at(truth_table, order, n)), order, n)
        for order in named_orders(inputs)
    ]
    if (walked := _walked(truth_table, n)) is not None:
        programs.append(walked)
    return min(programs, key=len)


def _branched(diagram: SubtreeDiagram, order: Sequence[int], n: int) -> str:
    """Read every input into its own register, then branch on them in ``order``."""
    registers = [0, 2, *range(4, n + 2)][:n]
    lines = [*_SETUP, *(f"{register} {register} -3" for register in registers)]

    def enter(key: int) -> _Branch | None:
        if key not in diagram.halves:
            lines.extend(_LEAVES[key % 2])
            return None
        return registers[order[diagram.level[key]]], *diagram.halves[key]

    return _laid(lines, diagram.root, enter)


def _walked(truth_table: str, n: int) -> str | None:
    """Run a state machine over the inputs, a block of lines a state, or None.

    The state is the block that runs, so only the count of inputs left is
    held: in register ``count``, down to register 4's 4.  A block prints its
    answer at that value and else reads, counts and branches on the bit.
    Leading ignored inputs are read first.
    """
    skip = essential_inputs(truth_table, n)[0]
    found = machine(read_at(truth_table, list(range(skip, n)), n), states=64)
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    # A register loads its own number; registers 0 to 4 are taken.
    count = n - skip + 4
    lines = [*["0 0 -3"] * skip, *_SETUP, f"{count} {count} 0", "4 4 0"]

    def enter(state: int) -> _Branch:
        lines.append(f"{count} 4 {len(lines) + 3}")
        lines.extend([*_LEAVES[answers[state]], "2 2 -3", f"1 {count} -4"])
        return 2, moves[0][state], moves[1][state]

    return _laid(lines, start, enter)


def _laid(lines: list[str], start: int, enter: Callable[[int], _Branch | None]) -> str:
    """Lay each node below ``start`` once, its 1 side straight after it.

    ``enter`` appends a node's own lines and returns the register it tests and
    its two sides, or None where it halts.
    """
    jumps: list[tuple[int, int]] = []  # line, node
    at: dict[int, int] = {}
    todo = [start]
    while todo:
        key = todo.pop()
        while key not in at:
            at[key] = len(lines)
            if (branch := enter(key)) is None:
                break
            register, zero, key = branch
            if zero != key:
                jumps.append((len(lines), zero))
                lines.append(f"{register} 1")
                todo.append(zero)
            if key in at:
                jumps.append((len(lines), key))
                lines.append("1 3")
    for line, node in jumps:
        lines[line] += f" {at[node]}"
    return "\n".join(lines)


def _aligned(program: str) -> str:
    """Right-align the three fields of every line."""
    rows = [line.split() for line in program.split("\n")]
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        " ".join(field.rjust(width) for field, width in zip(row, widths, strict=True))
        for row in rows
    )


def iebel_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output lines its fields up in columns."""
    text = iebel(request.table)
    return _aligned(text) if request.balance else text
