"""A shared tree of gates on horizontal tracks, each gate between its inputs.

A choice between two subtables is ``(~x AND zero) OR (x AND one)``, less the
gates a constant arm makes needless, or one ``x`` between a subtable and
its complement; an input's ``~`` is shared.  Input ``i``
leaves its port on row ``2i``, and a signal keeps its row until its last read.
A gate sits on the first row at or below its upper input's with it and the rows
around it free, its inputs' own rows counting free.  A vertical leg joins each
input's row to the gate's corner, crossing others with ``=``; where the gate
falls past its lower input, that signal first moves down in a column of its own.
Gates take three columns each, junctions stay two apart, and different signals
never touch.  The drawing is reparsed: one that joins two signals, or binds a
gate to the wrong ones, raises rather than ships.
"""

from __future__ import annotations

from collections import Counter
from functools import cache
from typing import TYPE_CHECKING, NamedTuple

from esolangs.generation.decision import reduced_diagram
from esolangs.languages.circuit_diagram.interpreter._parse import _Grid, _Parser

if TYPE_CHECKING:
    from collections.abc import Sequence


class _Gate(NamedTuple):
    """A gate and its input signals: ports first, then each gate's output."""

    kind: str
    inputs: tuple[int, ...]


def gates(table: str, used: Sequence[int], ports: int) -> tuple[list[_Gate], int]:
    """Return the tree's gates in drawing order, and the signal it answers with."""
    nodes, root = reduced_diagram(table, len(used))
    found: list[_Gate] = []

    def gate(kind: str, *inputs: int) -> int:
        found.append(_Gate(kind, inputs))
        return ports + len(found) - 1

    @cache
    def opposite(node: int, other: int) -> bool:
        """Say whether two subtables differ in every row."""
        if node < 2 or other < 2:
            return node + other == 1
        (level, *arms), (at, *others) = nodes[node], nodes[other]
        return level == at and all(map(opposite, arms, others))

    def parity(node: int) -> tuple[str, int] | None:
        """Return the gate and the arm a choice between opposites takes."""
        _, zero, one = nodes[node]
        if zero < 2 or not opposite(zero, one):
            return None
        # An input is read as it is, not through its ``~``.
        return ("X", one) if nodes[one][1:] == (0, 1) else ("x", zero)

    order: dict[int, None] = {}

    def visit(node: int) -> None:
        """Order the subtrees first, the 0's before the 1's."""
        if node > 1 and node not in order:
            whole = parity(node)
            for arm in nodes[node][1:] if whole is None else whole[1:]:
                visit(arm)
            order[node] = None

    visit(root)
    chosen = [(node, *nodes[node]) for node in order if parity(node) is None]
    # ``0/x`` and ``x/1`` read the input alone.
    levels = {level for _, level, zero, one in chosen if zero != 0 and one != 1}
    negated = {level: gate("~", used[level]) for level in sorted(levels)}
    signals: dict[int, int] = {}
    for node in order:
        level, zero, one = nodes[node]
        port = used[level]
        if (whole := parity(node)) is not None:
            out = gate(whole[0], port, signals[whole[1]])
        elif zero > 1 and one > 1:
            off = gate("a", negated[level], signals[zero])
            out = gate("o", off, gate("a", port, signals[one]))
        elif one > 1:
            arm = signals[one]
            out = gate("o", negated[level], arm) if zero else gate("a", port, arm)
        elif zero > 1:
            arm = signals[zero]
            out = gate("o", port, arm) if one else gate("a", negated[level], arm)
        else:
            out = negated[level] if zero else port
        signals[node] = out
    return found, signals[root]


class _Tracks:
    """Cells drawn so far, and the row each signal holds."""

    def __init__(self, reads: Counter[int], ports: int) -> None:
        self.left = reads
        self.cells = {(2 * port, 0): "-" for port in range(ports)}
        self.row = {port: 2 * port for port in range(ports) if reads[port]}
        self.end = dict.fromkeys(range(ports), 0)
        # An unread port's dash reaches into the first junction column.
        self.taken = {2 * port for port in range(ports)}
        self.unread = self.taken - {*self.row.values()}
        self.column = 1  # of the next junctions

    def free(self, row: int, length: int) -> int:
        """Return the first of ``length`` free rows from ``row`` down."""
        while not self.taken.isdisjoint(range(row, row + length)):
            row += 1
        return row

    def reach(self, signal: int, row: int) -> None:
        """Run ``signal`` right to the junction column, and there to ``row``."""
        start, x = self.row[signal], self.column
        for col in range(self.end[signal] + 1, x):
            self._cross(start, col, "-", "|")
        for at in range(min(start, row) + 1, max(start, row)):
            self._cross(at, x, "|", "-")
        self.cells[start, x] = self.cells[row, x] = "."
        self.end[signal] = x

    def _cross(self, row: int, col: int, own: str, other: str) -> None:
        crossed = self.cells.get((row, col)) == other
        self.cells[row, col] = "=" if crossed else own

    def hold(self, signal: int, row: int) -> None:
        self.row[signal] = row
        self.taken.add(row)

    def advance(self, columns: int) -> None:
        self.column += columns
        self.taken -= self.unread
        self.unread = set()

    def place(self, gate: _Gate, out: int) -> tuple[int, int]:
        """Draw ``gate`` driving ``out``, and return its cell."""
        if gate.kind == "~":
            # The free row nearest its input, below on a tie.
            (source,) = gate.inputs
            start = self.row[source]
            row = self.free(start + 1, 1)
            above = (at for at in range(start - 1, 2 * start - row, -1))
            row = next((at for at in above if at >= 0 and at not in self.taken), row)
            slots = {source: row}
        else:
            upper, lower = sorted(gate.inputs, key=self.row.__getitem__)
            own = {self.row[upper], self.row[lower]}
            self.taken -= own
            row = self.free(self.row[upper], 3) + 1
            self.taken |= own
            if row + 1 > self.row[lower]:
                self.reach(lower, row + 1)
                self.taken.remove(self.row[lower])
                self.hold(lower, row + 1)
                self.advance(2)
            slots = {upper: row - 1, lower: row + 1}
        for source, slot in slots.items():
            self.reach(source, slot)
        for source in gate.inputs:
            self.left[source] -= 1
            if not self.left[source]:
                self.taken.remove(self.row[source])
        cell = row, self.column + 1
        self.cells[cell] = gate.kind
        self.end[out] = self.column + 1
        self.hold(out, row)
        self.advance(3)
        return cell


def gate_tree(
    table: str, used: Sequence[int], ports: int, *, ceiling: int | None = None
) -> str | None:
    """Draw ``table`` over the ``used`` ports.

    None where even three columns a gate, by the ports' rows, exceeds
    ``ceiling``: random tables are 1,000 times the lookup at n=14, and drawing
    them took most of generation.
    """
    if len({*table}) == 1:
        # A source loads after every port has read.
        return "-\n" * ports + "()"[int(table[0])] + "-:"
    planned, root = gates(table, used, ports)
    if ceiling is not None and (3 * len(planned) + 2) * (2 * ports - 1) > ceiling:
        return None
    reads = Counter(source for gate in planned for source in gate.inputs)
    reads[root] += 1
    tracks = _Tracks(reads, ports)
    at = {tracks.place(gate, out): out for out, gate in enumerate(planned, ports)}
    tracks.reach(root, tracks.row[root])
    tracks.cells[tracks.row[root], tracks.column] = ":"
    lines: list[list[str]] = [
        [] for _ in range(1 + max(row for row, _ in tracks.cells))
    ]
    for (row, col), char in sorted(tracks.cells.items()):
        lines[row] += [" "] * (col - len(lines[row])) + [char]
    text = "\n".join(map("".join, lines))
    _check(text, planned, root, ports, at)
    return text


def _check(
    text: str,
    planned: list[_Gate],
    root: int,
    ports: int,
    at: dict[tuple[int, int], int],
) -> None:
    """Raise unless each wiring carries one signal and each gate reads its own."""
    lines = text.split("\n")
    if [row for row, line in enumerate(lines) if line.startswith("-")] != [
        2 * port for port in range(ports)
    ]:
        raise AssertionError("an input port is missing or added")
    parser = _Parser(_Grid(lines))
    signal: dict[int, int] = {}
    for wiring in parser.wirings:
        for port in range(ports):
            if (2 * port, 0) in wiring.cells and signal.setdefault(
                id(wiring), port
            ) != port:
                raise AssertionError("a wire joins two ports")
    drawn = [gate for gate in parser.gates if gate.kind != ":"]
    for gate in drawn:
        out = at[gate.row, gate.col]
        if [signal.setdefault(id(wire), out) for wire in gate.outputs] != [out]:
            raise AssertionError("a gate drives another signal")
    if len(drawn) != len(planned) or len(signal) != len(parser.wirings):
        raise AssertionError("the drawing has other gates or wires than planned")
    for gate in parser.gates:
        wanted = (
            (root,)
            if gate.kind == ":"
            else planned[at[gate.row, gate.col] - ports].inputs
        )
        if sorted(signal[id(wire)] for wire in gate.inputs) != sorted(wanted):
            raise AssertionError("a gate reads another signal")
