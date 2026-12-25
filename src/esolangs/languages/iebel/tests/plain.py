"""The simplest IEBEL generator: read every input, then a full tree of jumps.

Registers 1 and 3 hold the digits 1 and 0, and each input is read into a
register of its own.  A node jumps past the 1 side unless its input equals
register 1; a leaf prints a digit.
"""

from itertools import count
from types import SimpleNamespace


def plain(table: str) -> str:
    inputs = len(table).bit_length() - 1
    registers = [0, 2, *range(4, inputs + 2)][:inputs]
    lines = ["1 49 0", "3 48 0", *(f"{at} {at} -3" for at in registers)]

    def draw(entries: str, below: list[int]) -> None:
        if not below:
            lines.extend(["1 3 -2" if entries == "1" else "3 1 -2", "0 0 -1"])
            return
        half = len(entries) // 2
        branch = len(lines)
        lines.append("")
        draw(entries[half:], below[1:])
        lines[branch] = f"{below[0]} 1 {len(lines)}"
        draw(entries[:half], below[1:])

    draw(table, registers)
    return "\n".join(lines)


def _unshared(table: str) -> SimpleNamespace:
    """Return the full tree: leaf ``i`` is ``2 * i`` plus its answer."""
    nodes = count(-1, -1)
    halves: dict[int, tuple[int, int]] = {}
    level: dict[int, int] = {}

    def node(start: int, size: int, depth: int) -> int:
        if size == 1:
            return 2 * start + int(table[start])
        key, half = next(nodes), size // 2
        halves[key] = node(start, half, depth + 1), node(start + half, half, depth + 1)
        level[key] = depth
        return key

    return SimpleNamespace(root=node(0, len(table), 0), halves=halves, level=level)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _, n: [*range(n)]),
    "shared subtrees": ("SubtreeDiagram", _unshared),
    "orders": ("named_orders", lambda inputs: [inputs]),
    "marked words": ("_marked", None),
    "run-on banks": ("_run_on", None),
    "state walk": ("machine", None),
}
