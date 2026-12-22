"""A shared fold drawn on horizontal tracks, each gate between its inputs.

Every signal is a track: input ``i`` leaves its port on row ``2i`` and a
gate's output runs right from its glyph.  Gates take three columns each in
fold order -- input junctions, glyph, output dash.  A gate sits on the first
row ``r`` at or below its upper input's track with ``r-1, r, r+1`` free, the
upper input's own row counting free for ``r-1`` and the lower's for ``r+1``.
A vertical leg at the junction column joins each track to its slot, crossing
other tracks with ``=``, so a gate whose inputs are two rows apart reads both
straight across (two-input AND is ``-.`` / ``  a-:`` / ``-.``).  When ``r+1``
passes the lower track, that track first moves there in a junction column of
its own.  A track's row frees after its last read; a segment tree finds each
window in O(log) rows.

``~`` reads its level cell, so it takes the free row nearest its input.  An
ignored port's dash reaches into the first junction column, so its row stays
occupied until that column is passed.  Junction columns are at least two
apart and a gate's slots two rows apart, so different signals' junctions
never touch.  The rendered drawing is reparsed: a wiring joining two
signals, or a gate reading or driving the wrong one, raises rather than ship.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from esolangs.languages.circuit_diagram.generator.layout import _Layout
from esolangs.languages.circuit_diagram.interpreter._parse import _Grid, _Parser

if TYPE_CHECKING:
    from collections.abc import Sequence

    from esolangs.languages.circuit_diagram.generator import _Dag

#: Columns one gate takes: input junctions, glyph, output dash.
_GATE_COLUMNS = 3
#: Columns a track move takes: its junction and a clear column.
_MOVE_COLUMNS = 2


class _Reads:
    """Count each signal's reads, emitting nothing: the tracks' first pass."""

    atomic_mux = False

    def __init__(self) -> None:
        self.next_signal = 0
        self.reads: dict[int, int] = {}
        # The fold's sharing protocol; tracks take read counts from here.
        self.stride_of: dict[int, int] = {}
        self.pending: dict[int, int] = {}
        # Outputs of AND/OR-family gates: a root that is not one is a rail
        # or a rail's complement, which an inverted fold must still negate.
        self.gate_outputs: set[int] = set()

    def _signal(self, *inputs: int) -> int:
        for source in inputs:
            self.reads[source] = self.reads.get(source, 0) + 1
        signal = self.next_signal
        self.next_signal += 1
        return signal

    def input_bus(self) -> int:
        return self._signal()

    def invert(self, source: int) -> int:
        return self._signal(source)

    def gate(self, kind: str, left: int, right: int) -> int:  # noqa: ARG002
        out = self._signal(left, right)
        self.gate_outputs.add(out)
        return out

    def constant(self, source: int, kind: str) -> int:  # noqa: ARG002
        out = self._signal(source, source)
        self.gate_outputs.add(out)
        return out

    def output(self, source: int) -> None:
        """Count the print as a read, so the root always holds a track."""
        self.reads[source] = self.reads.get(source, 0) + 1

    def function_mux(  # pragma: no cover - atomic_mux is False
        self,
        selector: int,  # noqa: ARG002
        zero: int,  # noqa: ARG002
        one: int,  # noqa: ARG002
        *,
        flip: bool,  # noqa: ARG002
    ) -> int:
        raise AssertionError("tracks build three-gate muxes")

    def selectors(
        self, rails: list[int], complemented: set[int]
    ) -> list[list[int | None]]:
        """Return ``[rail, ~rail]`` per level, the complement only where read."""
        return [
            [rail, self.invert(rail) if level in complemented else None]
            for level, rail in enumerate(rails)
        ]


class TrackLayout(_Layout):
    """A track drawing; rendering reparses it before it can ship."""

    def __init__(self) -> None:
        """Start an empty drawing with no ports."""
        super().__init__()
        self.ports: list[int] = []
        self.port_owner: dict[int, int] = {}  # port row -> signal
        # (glyph column, row) -> (input signals, output signal)
        self.expected: dict[tuple[int, int], tuple[tuple[int, ...], int]] = {}

    def render(self) -> str:
        """Return the drawing's text, checked by the interpreter's parser."""
        text = super().render()
        _check(self, text)
        return text


class _Rows:
    """Free rows in a segment tree: first window and last free row in O(log)."""

    def __init__(self, size: int) -> None:
        self.size = 1 << max(1, (size - 1).bit_length())
        # Per node: free run at its left end, at its right end, and longest.
        self.left = [0] * (2 * self.size)
        self.right = [0] * (2 * self.size)
        self.best = [0] * (2 * self.size)
        self.width = [0] * (2 * self.size)
        for node in range(2 * self.size - 1, 0, -1):
            if node >= self.size:
                self.width[node] = self.left[node] = self.right[node] = 1
                self.best[node] = 1
            else:
                self.width[node] = 2 * self.width[2 * node]
                self.left[node] = self.right[node] = self.width[node]
                self.best[node] = self.width[node]

    def occupy(self, row: int) -> None:
        self._set(row, 0)

    def release(self, row: int) -> None:
        self._set(row, 1)

    def _set(self, row: int, free: int) -> None:
        node = row + self.size
        self.left[node] = self.right[node] = self.best[node] = free
        node //= 2
        while node:
            a, b = 2 * node, 2 * node + 1
            self.left[node] = self.left[a] + (
                self.left[b] if self.left[a] == self.width[a] else 0
            )
            self.right[node] = self.right[b] + (
                self.right[a] if self.right[b] == self.width[b] else 0
            )
            self.best[node] = max(
                self.best[a], self.best[b], self.right[a] + self.left[b]
            )
            node //= 2

    def window(self, start: int, length: int) -> int:
        """Return the first row ``>= start`` opening ``length`` free rows."""
        found, _ = self._window(1, 0, self.size, start, length, 0)
        if found is None:  # pragma: no cover - sized past every row in use
            raise AssertionError("track rows exhausted")
        return found

    def _window(
        self, node: int, lo: int, hi: int, start: int, length: int, run: int
    ) -> tuple[int | None, int]:
        """Search ``[lo, hi)`` from ``start``; ``run`` free rows end at ``lo``."""
        if hi <= start:
            return None, 0
        if lo >= start:
            if run + self.left[node] >= length:
                return lo - run, 0
            if self.best[node] < length:
                if self.left[node] == self.width[node]:
                    return None, run + self.width[node]
                return None, self.right[node]
        middle = (lo + hi) // 2
        found, run = self._window(2 * node, lo, middle, start, length, run)
        if found is not None:
            return found, 0
        return self._window(2 * node + 1, middle, hi, start, length, run)

    def last_free(self, end: int) -> int | None:
        """Return the last free row ``<= end``, if any."""
        return self._last(1, 0, self.size, end)

    def _last(self, node: int, lo: int, hi: int, end: int) -> int | None:
        if lo > end or not self.best[node]:
            return None
        if hi - lo == 1:
            return lo
        middle = (lo + hi) // 2
        found = self._last(2 * node + 1, middle, hi, end)
        return found if found is not None else self._last(2 * node, lo, middle, end)


class _Tracks(_Reads):
    """Second pass: place each gate between its inputs' tracks."""

    def __init__(self, reads: dict[int, int], inputs: int, places: int) -> None:
        super().__init__()
        self.left = dict(reads)
        self.layout = TrackLayout()
        self.row_of: dict[int, int] = {}  # live signal -> its row
        self.end: dict[int, int] = {}  # signal -> column its track has reached
        self.column = 2  # next glyph column; column 0 holds the ports
        # A placement opens at most three rows past the last in use, and a
        # gate moves at most one track.
        self.rows = _Rows(2 * inputs + 6 * places + 8)
        # An ignored port's dash reaches into the first junction column.
        self.blocked: list[int] = []

    def _signal(self, *inputs: int) -> int:  # noqa: ARG002 - reads come from pass one
        signal = self.next_signal
        self.next_signal += 1
        return signal

    def _hold(self, signal: int, row: int) -> None:
        self.row_of[signal] = row
        self.rows.occupy(row)

    def _drop(self, signal: int) -> None:
        self.rows.release(self.row_of.pop(signal))

    def _advance(self, columns: int) -> None:
        self.column += columns
        for row in self.blocked:
            self.rows.release(row)
        self.blocked.clear()

    def _window(self, start: int, *own: int) -> int:
        """First of three free rows from ``start``, ``own`` rows counted free."""
        for row in own:
            self.rows.release(row)
        found = self.rows.window(start, 3)
        for row in own:
            self.rows.occupy(row)
        return found

    def _extend(self, signal: int, x: int) -> None:
        """Run ``signal``'s track right to a junction at column ``x``."""
        row = self.row_of[signal]
        self.layout.run_horizontal(self.end[signal], x, row, signal)
        self.layout.junction(x, row, signal)
        self.end[signal] = x

    def _leg(self, signal: int, x: int, row: int) -> None:
        """Join ``signal``'s junction at column ``x`` to a junction at ``row``."""
        start = self.row_of[signal]
        if row != start:
            self.layout.run_vertical(x, start, row, signal)
            self.layout.junction(x, row, signal)

    def _read(self, signal: int) -> None:
        self.left[signal] -= 1
        if not self.left[signal]:
            self._drop(signal)

    def _move(self, signal: int, row: int) -> None:
        """Carry ``signal``'s track to ``row`` in a junction column of its own."""
        x = self.column - 1
        self._extend(signal, x)
        self._leg(signal, x, row)
        self._drop(signal)
        self._hold(signal, row)
        self._advance(_MOVE_COLUMNS)

    def _place(
        self, glyph: str, inputs: tuple[int, ...], slots: tuple[int, ...], row: int
    ) -> int:
        x = self.column - 1
        # A constant draws its own slots and passes none.
        for signal, slot in zip(inputs, slots, strict=False):
            self._extend(signal, x)
            self._leg(signal, x, slot)
        for signal in inputs:
            self._read(signal)
        out = self._signal()
        self.layout.glyph(x + 1, row, glyph)
        self.layout.expected[(x + 1, row)] = (inputs, out)
        self.end[out] = x + 1
        if self.left.get(out):
            self._hold(out, row)
        self._advance(_GATE_COLUMNS)
        return out

    def input_bus(self) -> int:
        signal = self._signal()
        row = 2 * len(self.layout.ports)
        self.layout.ports.append(row)
        self.layout.glyph(0, row, "-")
        self.layout.port_owner[row] = signal
        if self.left.get(signal):
            self._hold(signal, row)
            self.end[signal] = 0
        else:
            self.rows.occupy(row)
            self.blocked.append(row)
        return signal

    def gate(self, kind: str, left: int, right: int) -> int:
        (upper, top), (lower, bottom) = sorted(
            ((left, self.row_of[left]), (right, self.row_of[right])),
            key=lambda pair: pair[1],
        )
        # The gate's row and the two around it: free, or the matching input's.
        row = self._window(top, top, bottom) + 1
        if row + 1 > bottom:
            self._move(lower, row + 1)
        out = self._place(kind, (upper, lower), (row - 1, row + 1), row)
        self.gate_outputs.add(out)
        return out

    def invert(self, source: int) -> int:
        """Put ``~`` on the free row nearest its input, below on a tie."""
        start = self.row_of[source]
        below = self.rows.window(start + 1, 1)
        above = self.rows.last_free(start - 1)
        row = below if above is None or below - start <= start - above else above
        return self._place("~", (source,), (row,), row)

    def constant(self, source: int, kind: str) -> int:
        """Feed one track to both inputs of a self-cancelling ``x``/``X``."""
        start = self.row_of[source]
        row = self._window(start, start) + 1
        x = self.column - 1
        self._extend(source, x)
        self._leg(source, x, row - 1)
        self.layout.run_vertical(x, row - 1, row + 1, source)
        self.layout.junction(x, row + 1, source)
        # Both slots are drawn; _place only reads the source twice.
        out = self._place(kind, (source, source), (), row)
        self.gate_outputs.add(out)
        return out

    def output(self, source: int) -> None:
        """Run the root right of everything drawn and print it."""
        x = self.column - 1
        row = self.row_of[source]
        self.layout.run_horizontal(self.end[source], x, row, source)
        self.layout.glyph(x, row, ":")
        self._read(source)


def _fold(builder: _Reads, dag: _Dag, rails: list[int], *, invert: bool) -> None:
    """Emit the fold and its output; both passes make the same calls."""
    from esolangs.languages.circuit_diagram.generator import _emit_dag

    selectors = builder.selectors(rails, dag.needed)
    result = _emit_dag(builder, selectors, dag, flip_root=invert)[dag.root]
    if isinstance(result, str):
        rail = rails[0]
        result = builder.constant(rail, "X" if (result == "1") ^ invert else "x")
    elif invert and result not in builder.gate_outputs:
        result = builder.invert(result)
    builder.output(result)


def track_fold(
    dag: _Dag,
    used: list[int],
    inputs: int,
    *,
    invert: bool,
    ceiling: int | None = None,
) -> TrackLayout | None:
    """Draw ``dag`` over the essential ``used`` ports of ``inputs``.

    Returns None without drawing when even its least possible area -- three
    columns a gate plus the print, by the port rows -- exceeds ``ceiling``:
    such a drawing cannot win the race.  Random tables are 1,000x their
    length on tracks at n=14..16 against 0.5x for the lookup, and drawing
    them took generation from 1.0 s to 7.5 s at n=16.
    """
    reads = _Reads()
    ports = [reads.input_bus() for _ in range(inputs)]
    _fold(reads, dag, [ports[i] for i in used], invert=invert)
    gates = reads.next_signal - inputs
    least = (_GATE_COLUMNS * gates + 2) * (2 * inputs - 1)
    if ceiling is not None and least > ceiling:
        return None
    tracks = _Tracks(reads.reads, inputs, gates)
    ports = [tracks.input_bus() for _ in range(inputs)]
    _fold(tracks, dag, [ports[i] for i in used], invert=invert)
    return tracks.layout


def _check(layout: TrackLayout, text: str) -> None:
    """Raise unless the parser sees one signal per wiring and the planned gates."""
    lines = text.splitlines()
    ports = [i for i, line in enumerate(lines) if line.lstrip().startswith("-")]
    if ports != layout.ports:
        raise AssertionError(f"port rows {ports}, planned {layout.ports}")
    parser = _Parser(_Grid(lines))
    owner = layout.junctions
    signal_of: dict[int, int] = {}
    for wiring in parser.wirings:
        signals = {
            owner[(col, row)] for row, col in wiring.cells if (col, row) in owner
        }
        signals |= {
            layout.port_owner[row]
            for row, col in wiring.cells
            if col == 0 and row in layout.port_owner
        }
        signals |= {
            signal for row, col in wiring.cells for signal in _runs_at(layout, col, row)
        }
        if len(signals) != 1:
            raise AssertionError(f"one wiring carries signals {sorted(signals)}")
        signal_of[id(wiring)] = signals.pop()
    gates = {(gate.col, gate.row): gate for gate in parser.gates if gate.kind != ":"}
    if gates.keys() != layout.expected.keys():
        raise AssertionError("the parsed gates are not the planned gates")
    for at, (inputs, out) in layout.expected.items():
        gate = gates[at]
        if sorted(signal_of[id(w)] for w in gate.inputs) != sorted(inputs):
            raise AssertionError(f"gate at {at} reads the wrong signals")
        if [signal_of[id(w)] for w in gate.outputs] != [out]:
            raise AssertionError(f"gate at {at} drives the wrong signal")


def _runs_at(layout: _Layout, col: int, row: int) -> set[int]:
    """Signals whose recorded runs cover ``(col, row)``."""
    found = {s for a, b, s in layout.horizontal.get(row, ()) if a <= col < b}
    found |= {s for a, b, s in layout.vertical.get(col, ()) if a <= row < b}
    return found


def balanced_and_or(
    table: str, inputs: int, used: Sequence[int] | None = None
) -> TrackLayout | None:
    """Draw a table with one ``1`` or one ``0`` as a balanced gate tree.

    ``table`` is over the ``used`` inputs (all by default); every port is
    drawn, an ignored one driving nothing.  Such a table is ``[NOT] AND`` of
    one literal per used input.  By De Morgan it is also ``[NOT] OR`` of the
    complements;
    the form with fewer ``~`` leaves wins.  Each level pairs adjacent
    subtrees, gate on the row below the upper one, and shares one
    three-column group; an odd one out runs on.  The tree is ``ceil(log2 n)``
    levels deep instead of the fold's ``n - 1``: n=8 AND is 15x11 cells, the
    chain's 15x23.
    """
    used = range(inputs) if used is None else used
    ones = table.count("1")
    if len(used) < 2 or 1 not in (ones, len(table) - ones):
        return None
    lone = "1" if ones == 1 else "0"
    literals = dict(zip(used, format(table.index(lone), f"0{len(used)}b"), strict=True))
    bits = "".join(literals.values())
    # AND of literals (x_i where bit i is 1) negates the 0 bits; the OR of
    # their complements negates the 1 bits.
    kind = "a" if bits.count("0") <= bits.count("1") else "o"
    negated = "0" if kind == "a" else "1"
    root = {"a1": "a", "a0": "A", "o1": "O", "o0": "o"}[kind + lone]

    layout = TrackLayout()
    end: dict[int, int] = {}
    signal = inputs
    # An ignored port's ``-`` would join a column-1 wire passing its row.
    junction = 3 if negated in bits else 1 if len(used) == inputs else 2
    level: list[tuple[int, int]] = []
    for i in range(inputs):
        row = 2 * i
        layout.ports.append(row)
        layout.glyph(0, row, "-")
        layout.port_owner[row] = i
        end[i] = 0
        if (bit := literals.get(i)) is None:
            continue
        if bit == negated:
            layout.glyph(1, row, "~")
            layout.expected[(1, row)] = ((i,), signal)
            end[signal] = 1
            level.append((signal, row))
            signal += 1
        else:
            level.append((i, row))

    def reach(source: int, row: int) -> None:
        layout.run_horizontal(end[source], junction, row, source)
        layout.junction(junction, row, source)
        end[source] = junction

    while len(level) > 1:
        paired: list[tuple[int, int]] = []
        for (upper, top), (lower, bottom) in zip(
            level[::2],
            level[1::2],
            strict=False,  # an odd one out runs on
        ):
            reach(upper, top)
            reach(lower, bottom)
            row = top + 1
            if bottom != row + 1:
                layout.run_vertical(junction, bottom, row + 1, lower)
                layout.junction(junction, row + 1, lower)
            glyph = root if len(level) == 2 else kind
            layout.glyph(junction + 1, row, glyph)
            layout.expected[(junction + 1, row)] = ((upper, lower), signal)
            end[signal] = junction + 1
            paired.append((signal, row))
            signal += 1
        level = paired + level[len(paired) * 2 :]
        junction += _GATE_COLUMNS
    ((result, row),) = level
    layout.run_horizontal(end[result], junction, row, result)
    layout.glyph(junction, row, ":")
    return layout
