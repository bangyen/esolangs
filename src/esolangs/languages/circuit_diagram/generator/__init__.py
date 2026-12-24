"""Circuit Diagram Boolean program generator: a folded lookup or a mux fold.

Most tables ship as a lookup built from functions (:mod:`.folded_table`): one
wire carries the table and each input halves it. A structured table's fold,
below, replaces it where its rectangle is smaller. A table of few weighted
sums of its inputs adds them up instead (:mod:`.summed`), and one that cannot
tell some essential inputs apart counts each such class (:mod:`.counted`).
Where the leading inputs leave only two tables, two lookups may be joined by
one gate (:mod:`.split`).  A table a small state machine answers is also drawn
as a stage an input, a wire a state (:mod:`.walk`; at n=12 ``11`` adjacent
3,137 -> 1,118 chars, ``111`` contained 3,245 -> 1,962).

Each of ``n`` inputs arrives on its own line as a ``-`` input port (not one
``-n-`` multi-wire, which would need a ``<`` splitter tree back to rails).
A left-to-right binary-carry fold combines adjacent cofactors: equal ones
share a signal, ``0/1`` is the selector itself, the rest use a one- or
atomic mux rule. Its one shared function definition contains the native
NOT/AND/AND/OR circuit and counts toward source area. The answer prints
through ``:``. Whole constants use
native ``(``/``)`` sources after isolated input ports; subtrees still use
self-fed ``x``/``X`` gates. A
(negated) projection is one direct wire instead: every port is drawn,
as each is read, but only the essential port's row runs on to the
``:``, through a ``~`` when negated.

Unconstrained, the fold is drawn on horizontal tracks (:mod:`.tracks`): each
gate sits on a free row between its inputs' tracks and reads them across, so
two-input AND is ``-.`` / ``  a-:`` / ``-.``.  A table with one ``1`` or one
``0`` is also drawn as a balanced AND/OR tree.  An explicit width uses the bus
drawing below, which bands.

Wires are a *model* of segments rendered to characters afterwards, not
painted in draw order.  Every signal owns a vertical bus column, every gate a
three-row band: a gate at ``(c, r)`` reads ``.`` cells at ``(c - 1, r - 1)``
and ``(c - 1, r + 1)`` and drives ``(c + 1, r)`` (the spec's AND sample).
Shared selectors make the network non-planar, so crossings are intended:
the spec's ``-=-`` carries a horizontal and a vertical wire independently
(horizontal alone ``-``, vertical ``|``, both ``=``, endpoint ``.``).  A
``.`` joins all eight neighbours, so diagonally adjacent junctions of
different signals would silently merge; the renderer checks that, and two
signals sharing a cell in one direction, and raises rather than emit a wrong
circuit.  A ``:`` prints in every generation its wire carries a value and a
wiring driven twice takes the XOR of its drivers, so each bus is written by
one gate or port.

A repeated subtree is built once (:func:`_dag`, hash-consed on ``(level,
zero, one)``); a shared output keeps its column group until its last read.
Shared results can remain live across input levels until their last use.
Wide unconstrained builds compare natural order and the complement table
with the root gate negated (``A``, ``O``); physical ports retain read order.

Size:
    One pass over the table. A lookup approaches 0.41 cells per entry beside
    O(n) rows of definitions; n=8 and: 113 chars, n=10 parity: 211 chars,
    n=10 random 1847: 1,708 chars, n=12 random 1847: 3,729 chars.
    Constants use 3(n+1) cells and 2n+3 chars, 4n below three inputs; n=8
    zero: 19 chars.

Decisions:
    Sharing repeated subtrees, area vs the unshared build, mean of 20 seeded
    tables at n=5 / 6 / 7: random 0.93 / 0.91 / 0.92; two random 8-row blocks
    tiled at random 0.83 / 0.48 / 0.35, four 0.84 / 0.62 / 0.47.
    The counter wins from six inputs: majority 845 -> 405 cells at n=6 and
    4,794 -> 1,035 at n=12 ([ablations.counted_table]). Two classes of six
    count in two fields: 4,862 -> 1,920 ([ablations.counted_classes]). Signed
    weights compare two six-bit numbers in 2,070 ([ablations.signed_sums]).
"""

from functools import cache
from typing import Any, Literal, NamedTuple, Protocol

from esolangs.generation.decision import reduced_diagram
from esolangs.generation.grid import grid_width, narrowest_grid
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    InputProjection,
    counted_lookup,
    essential_inputs,
    read_at,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.circuit_diagram.generator.columns import _FreeColumns
from esolangs.languages.circuit_diagram.generator.counted import (
    CountedTable,
    address_bits,
)
from esolangs.languages.circuit_diagram.generator.folded_table import (
    FoldedTable,
    folded_tables,
)
from esolangs.languages.circuit_diagram.generator.layout import (
    _Layout,
    _layout_area,
    _resolve_order,
)
from esolangs.languages.circuit_diagram.generator.split import (
    SplitTable,
    split_circuits,
)
from esolangs.languages.circuit_diagram.generator.summed import SummedTable
from esolangs.languages.circuit_diagram.generator.tracks import (
    balanced_and_or,
    track_fold,
)
from esolangs.languages.circuit_diagram.generator.walk import walk_circuit
from esolangs.runtime._program import Program

# Gate characters used by muxes and the two self-fed constant forms.
_GateGlyph = Literal["a", "o", "A", "O", "x", "X"]
_ConstGlyph = Literal["x", "X"]

__all__ = ["circuit_diagram"]


class _GateSink(Protocol):
    """What the fold emits gates into: the bus builder or the track layout."""

    atomic_mux: bool
    stride_of: dict[int, int]
    pending: dict[int, int]

    def gate(self, kind: _GateGlyph, left: int, right: int) -> int: ...

    def function_mux(
        self, selector: int, zero: int, one: int, *, flip: bool
    ) -> int: ...


# Spacing.  Buses are two columns apart and gate bands two rows apart, so
# that no two junctions of different signals ever land within one cell of
# each other (see the module docstring's note on the eight-way ``.``).
_COL_STEP = 2
_ROW_STEP = 2

_COMPLEMENT = str.maketrans("01", "10")
# Columns the output dash and colon add past the final gate group, so
# banding rebuilds this much narrower when the first attempt is too wide.
_OUTPUT_GLYPH_COLUMNS = 2
_NARROW_GATE_STRIDE = 4


class _Builder:
    """Allocates buses and gate bands, and records their wiring.

    A *bus* is a vertical column carrying one signal, written once and read
    by any number of gates.  A gate occupies a three-row band and leaves its
    result on a fresh bus.
    """

    atomic_mux = False

    def __init__(self, *, narrow: bool = False) -> None:
        """Start an empty build."""
        # Input junction, gate, output junction, then one clear column:
        # different signals' junctions must remain two cells apart.
        self.gate_stride = _NARROW_GATE_STRIDE if narrow else 3 * _COL_STEP
        self.layout = _Layout()
        self.next_column = 1
        self.next_row = 0
        self.next_signal = 0
        # signal id -> (column, topmost row the bus has reached)
        self.buses: dict[int, tuple[int, int]] = {}
        # Width banding: the width bands stay inside, once asked for, and the
        # column a new band starts at.
        self.limit: int | None = None
        self.band_start = 0
        # Unread intermediate signals, in creation order: what a band carries.
        self.live: list[int] = []
        # Reads a shared gate output still awaits; it is released on the last.
        self.pending: dict[int, int] = {}
        # Recyclable column groups.  Only a *gate's* output enters here:
        # rails are shared, and a mux result dies at its one read.
        self.stride_of: dict[int, int] = {}
        self.free_strides = _FreeColumns()

    def _new_signal(self) -> int:
        """Return a fresh signal id."""
        signal = self.next_signal
        self.next_signal += 1
        return signal

    def _new_column(self) -> int:
        """Return a fresh bus column, right of every bus column in use.

        Input rails only.  A rail is read by every mux level that selects it,
        so it is live for the whole drawing and its column is never given
        back; :func:`_gate_columns` is where the recycling happens.
        """
        column = self.next_column
        self.next_column += _COL_STEP
        return column

    def _gate_columns(self, after: int = -1) -> tuple[int, int]:
        """Reserve the columns one gate needs: its inputs, glyph, and output.

        Three consecutive columns are taken at once -- the input junctions,
        the gate itself, and the bus it drives -- so no earlier bus can run
        down through any of them: one through the input junction would make
        a single wiring of the gate's input and output, which the interpreter
        rejects.
        """
        # A dead group is reused, which is safe two ways.  Rows: the drawing
        # only moves *down* (``_new_band`` hands out increasing rows, ``_tap``
        # extends buses downward), so a recycled group's old wiring ends above
        # whatever is drawn into it.  Columns: a gate must sit *right* of every
        # bus it reads (``after`` is the rightmost), or the tap would cross the
        # gate's own glyph (:class:`_Layout` refuses it).
        first = self.free_strides.take_after(after - _COL_STEP)
        if first is None:
            first = self.next_column
            self.next_column += self.gate_stride
        return first, first + _COL_STEP

    def _band(self) -> None:
        """Start a fresh band of columns, carrying the live signals back left.

        A gate must sit right of every bus it reads, so a group freed behind
        the drawing can never be handed out again, and width grows with the
        network's depth.  A band *moves* every live signal to a column near
        the left and frees all the columns behind it.  A mux layout's floor
        is what a band cannot reclaim -- the rails and complements, live for
        the whole drawing -- plus the carried shared signals and one gate group.
        The carried set depends on subtree reuse, not just the input count.

        :meth:`_tap` does the move (down then left, one wiring with one
        driver, crossing the rails with ``=``).  Each carried signal takes
        its own row, since two horizontal runs on one row would collide.

        Resetting the column counter is safe as group reuse is: the drawing
        only moves down, so a re-used column is entered below everything the
        last band left in it.
        """
        self._carry_live_signals()
        self._reset_band_columns()

    def _carry_live_signals(self) -> None:
        """Move every live signal to its own column at the band's left."""
        for offset, signal in enumerate(self.live):
            column = self.band_start + offset * _COL_STEP
            row = self._new_band()
            self._tap(signal, column, row)
            self.buses[signal] = (column, row)

    def _reset_band_columns(self) -> None:
        """Free every column behind the band and restart allocation left."""
        # A carried signal owns a column, not a gate group, so releasing it
        # gives nothing back.  It stays in ``live``: a later band must carry
        # it again, or that band hands its column to another signal.
        self.stride_of.clear()
        self.free_strides.clear()
        self.next_column = self.band_start + len(self.live) * _COL_STEP

    def _gate_placement(self, *signals: int) -> tuple[int, int, int]:
        """Reserve a gate group and band row reading ``signals``.

        Past a requested width, :meth:`_band` carries the live signals left
        before the group is chosen, so the inputs' columns are re-read after
        it.  Returns ``(first column, gate column, band row)``.
        """
        after = max(self.buses[signal][0] for signal in signals)
        if not self._room(after):
            self._band()
            after = max(self.buses[signal][0] for signal in signals)
        first, column = self._gate_columns(after)
        return first, column, self._new_band()

    def _room(self, after: int) -> bool:
        """Whether a gate reading up to ``after`` fits without a new band."""
        if self.limit is None:
            return True
        if self.free_strides.first_after(after - _COL_STEP) is not None:
            return True
        return self.next_column + self.gate_stride <= self.limit

    def _release(self, signal: int) -> None:
        """Give back ``signal``'s column group, if it owns one to give.

        Called once the signal has been read into the gate that consumes
        it.  A rail or a complement is not in :attr:`stride_of` at all and
        so is never released; a gate output is removed as it is released, so
        a second call cannot hand the same group out twice.
        """
        stride = self.stride_of.pop(signal, None)
        if stride is not None:
            self.free_strides.add(stride)
        if signal in self.live:
            self.live.remove(signal)

    def _read(self, signal: int) -> None:
        """Count one read of ``signal``, releasing it after its last."""
        left = self.pending.get(signal)
        if left is None or left <= 1:
            self.pending.pop(signal, None)
            self._release(signal)
        else:
            self.pending[signal] = left - 1

    def _new_band(self) -> int:
        """Return the centre row of a fresh three-row gate band."""
        row = self.next_row + 1
        self.next_row += 2 + _ROW_STEP
        return row

    def input_bus(self) -> int:
        """Draw one input line and return the signal its bit arrives on.

        Each input owns a row, in the order the interpreter reads the bits.
        """
        # One bus column is enough: a port has no glyph, inputs or output
        # column, and a gate's three columns left two empty columns per input
        # for later wires to cross.
        signal = self._new_signal()
        column = self._new_column()
        row = self.next_row
        self.next_row += _ROW_STEP

        self.layout.input_port(row, column, signal)
        self.buses[signal] = (column, row)
        return signal

    def selectors(
        self, rails: list[int], complemented: set[int]
    ) -> list[list[int | None]]:
        """Return ``[rail, ~rail]`` per level, the complement only where read."""
        return [
            [rail, self.invert(rail) if level in complemented else None]
            for level, rail in enumerate(rails)
        ]

    def invert(self, source: int) -> int:
        """Return a signal carrying ``~source``, computed once.

        Bands the same way :meth:`gate` does.  The complements are built
        before a limit is set, so this only ever fires for the ``~`` that
        inverts a dense table's result -- which is one gate past the whole
        network and was exactly the one that ran over the width.
        """
        _, column, row = self._gate_placement(source)

        # ``~`` reads the cell level with it, so the tap has to end on the
        # junction immediately to its left rather than short of it.
        self._tap(source, column - 1, row)
        self.layout.glyph(column, row, "~")

        return self._drive(column + 1, row)

    def gate(self, kind: _GateGlyph, left: int, right: int) -> int:
        """Place a two-input ``kind`` gate and return its output signal.

        The group is taken before the inputs are read and they are released
        after, so a gate is never handed the group it reads out of.
        """
        first, column, row = self._gate_placement(left, right)

        self._tap(left, column - 1, row - 1)
        self._tap(right, column - 1, row + 1)
        self.layout.glyph(column, row, kind)

        return self._drive_gate_output(column, row, first, left, right)

    def _drive_gate_output(
        self, column: int, row: int, first: int, left: int, right: int
    ) -> int:
        """Drive a placed gate's output bus, then release its two inputs."""
        signal = self._drive(column + 1, row)
        self.stride_of[signal] = first
        if self.limit is not None:
            self.live.append(signal)
        self._read(left)
        self._read(right)
        return signal

    def function_mux(self, selector: int, zero: int, one: int, *, flip: bool) -> int:
        """Route three isolated pins into one atomic mux; count its definition."""
        first, column, row = self._gate_placement(selector, zero, one)
        row += 1
        self.next_row += 2
        self._tap(selector, column - 2, row - 2)
        self._tap(zero, column - 1, row)
        self._tap(one, column - 2, row + 2)
        self.layout.glyph(column - 1, row - 1, "\\")
        self.layout.glyph(column - 1, row + 1, "/")
        self.layout.glyph(column, row, "M")
        self.layout.prefix = _mux_prefix()
        result = self._drive(column + 1, row)
        self.stride_of[result] = first
        if self.limit is not None:
            self.live.append(result)
        for signal in (selector, zero, one):
            self._read(signal)
        if not flip:
            return result
        inverted = self.invert(result)
        # _finish_fold distinguishes an already-negated gate from a bare rail.
        self.stride_of[inverted] = self.buses[inverted][0] - _COL_STEP - 1
        self._read(result)
        return inverted

    def constant(self, source: int, kind: _ConstGlyph) -> int:
        """Return a constant signal, from one bus fed to both gate inputs.

        ``x`` of a value with itself is always 0 and ``X`` always 1, so a
        constant table needs no muxes.  Both of the gate's inputs come
        from the same bus, which the interpreter accepts because the wiki's
        own constant-output circuit is drawn that way.
        """
        _, column = self._gate_columns(self.buses[source][0])
        row = self._new_band()

        self._tap(source, column - 1, row - 1)
        self.layout.run_vertical(column - 1, row - 1, row + 1, source)
        self.layout.junction(column - 1, row + 1, source)
        self.layout.glyph(column, row, kind)

        return self._drive(column + 1, row)

    def _drive(self, column: int, row: int) -> int:
        """Return a fresh signal driven from a junction at ``(column, row)``."""
        signal = self._new_signal()
        self.layout.junction(column, row, signal)
        self.buses[signal] = (column, row)
        return signal

    def output(self, source: int) -> None:
        """Draw the ``:`` that prints ``source``'s value.

        ``:`` reads only a ``-`` directly to its left, so the signal moves one
        cell along from the junction its bus ends on.
        """
        # No band is reserved: the bus is the last one built, so its row is
        # free to the right; a fresh band would stair-step small circuits.
        column, row = self.buses[source]
        self.layout.glyph(column + 1, row, "-")
        self.layout.glyph(column + 2, row, ":")

    def _tap(self, signal: int, x: int, y: int) -> None:
        """Extend ``signal``'s bus down to row ``y`` and end it at ``(x, y)``.

        The bus runs down its own column to the target row, then along that
        row to ``x``.  Both legs carry the same signal as the bus, so the
        whole path is one wiring -- a tap reads the bus, it does not drive
        it.
        """
        column, reached = self.buses[signal]
        # A leg is skipped when the bus already sits on the tap's row or
        # column; the layout never produces that, but a head-on tap would
        # otherwise draw a zero-length run and a junction on top of the bus.
        if y != reached:  # pragma: no branch - a tap is never on the bus row
            self.layout.run_vertical(column, reached, y, signal)
            self.layout.junction(column, y, signal)
            self.buses[signal] = (column, y)
        if x != column:  # pragma: no branch - nor in the bus column
            self.layout.run_horizontal(column, x, y, signal)
            self.layout.junction(x, y, signal)


_Value = int | Literal["0", "1"]


def _signal(arm: _Value) -> int:
    """Narrow a mux arm the constant cases have already ruled out."""
    if not isinstance(arm, int):  # pragma: no cover - constants handled above
        raise AssertionError("unexpected constant mux arm")
    return arm


def _mux(
    builder: _GateSink,
    selectors: list[int | None],
    zero: _Value,
    one: _Value,
    *,
    flip: bool = False,
) -> _Value:
    """Return ``zero`` or ``one`` according to ``selector``.

    ``flip`` makes the last gate its negation (``A``, ``O``); a rail or
    constant result is returned plain, for the caller to invert.

    ``(~selector AND zero) OR (selector AND one)`` is a three-gate mux.
    The caller shares each selector's complement across its whole level.
    """
    if zero == one:
        return zero
    selector = selectors[0]
    if selector is None:  # pragma: no cover - every selector has a plain rail
        raise AssertionError("selector has no plain rail")
    if zero == "0" and one == "1":
        return selector
    # The plain rail's two rules come first: a level that only ever takes
    # them has no complement to read.
    if zero == "0":
        return builder.gate(_glyph("a", flip=flip), selector, _signal(one))
    if one == "1":
        return builder.gate(_glyph("o", flip=flip), selector, _signal(zero))
    if builder.atomic_mux and isinstance(zero, int) and isinstance(one, int):
        return builder.function_mux(selector, zero, one, flip=flip)
    negated = selectors[1]
    if negated is None:  # pragma: no cover - built before the fold
        raise AssertionError("selector has no complemented rail")
    if zero == "1" and one == "0":
        return negated
    if one == "0":
        return builder.gate(_glyph("a", flip=flip), negated, _signal(zero))
    if zero == "1":
        return builder.gate(_glyph("o", flip=flip), negated, _signal(one))
    return _three_gate_mux(
        builder, selector, negated, _signal(zero), _signal(one), flip=flip
    )


def _glyph(kind: Literal["a", "o"], *, flip: bool) -> _GateGlyph:
    """Return ``kind``, or its negation (``A`` NAND, ``O`` NOR) when ``flip``."""
    return "A" if flip and kind == "a" else "O" if flip else kind


def _three_gate_mux(
    builder: _GateSink,
    selector: int,
    negated: int,
    zero: int,
    one: int,
    *,
    flip: bool = False,
) -> int:
    """Keep the primitive basis for copied multi-output suffix forests."""
    off = builder.gate("a", negated, zero)
    on = builder.gate("a", selector, one)
    return builder.gate(_glyph("o", flip=flip), off, on)


@cache
def _mux_prefix() -> str:
    """Define the atomic mux with the same three native primitive gates."""
    builder = _Builder()
    selector, zero, one = [builder.input_bus() for _ in range(3)]
    negated = builder.invert(selector)
    builder.output(_three_gate_mux(builder, selector, negated, zero, one))
    return "{M\n" + builder.layout.render() + "\n}\n"


class _Dag(NamedTuple):
    """A shared Shannon-fold DAG; see :func:`_dag`."""

    ops: list[tuple[int, int, int, int]]
    root: int
    needed: set[int]
    reads: dict[int, int]


def _note_mux(
    needed: set[int], reads: dict[int, int], selector: int, zero: int, one: int
) -> None:
    """Record a new ``zero/one`` mux on ``selector``'s rail.

    ``0/x`` is ``selector AND x`` and ``x/1`` is ``selector OR x``: only the
    plain rail is read, as for ``0/1``; any other mux needs ``~selector``.
    """
    if zero != 0 and one != 1:
        needed.add(selector)
    for child in (zero, one):
        if child > 1:
            reads[child] = reads.get(child, 0) + 1


def _dag(truth_table: str, n: int) -> _Dag:
    """Return the fold as a shared DAG: ``(ops, root, needed, reads)``.

    ``ops`` lists each distinct mux ``(level, zero, one, node)`` once, in
    fold order; ids ``0``/``1`` are the constants.  Equal subtables are the
    same ``(level, zero, one)`` key, so a repeated subtree is built once and
    its signal read by every parent.  ``needed`` is the selector levels whose
    rule reads ``~selector``; ``reads`` is how many gates read each node.
    """
    nodes, root = reduced_diagram(truth_table, n)
    ops: list[tuple[int, int, int, int]] = []
    needed: set[int] = set()
    reads: dict[int, int] = {}
    identities = {0: 0, 1: 1}

    def visit(key: int) -> int:
        if key not in identities:
            level, zero, one = nodes[key]
            zero, one = visit(zero), visit(one)
            identity = identities[key] = len(identities)
            level = n - 1 - level
            ops.append((level, zero, one, identity))
            _note_mux(needed, reads, n - 1 - level, zero, one)
        return identities[key]

    # Preserve the carry fold's left-first postorder: layout ties use these ids.
    root = visit(root)
    return _Dag(ops, root, needed, reads)


def _emit_dag(
    builder: _GateSink,
    selectors: list[list[int | None]],
    dag: _Dag,
    *,
    flip_root: bool = False,
) -> dict[int, _Value]:
    """Emit shared muxes and retain their values for single or multiple roots.

    ``flip_root`` negates the root's last gate for free.
    """
    n = len(selectors)
    values: dict[int, _Value] = {0: "0", 1: "1"}
    for level, zero, one, node in dag.ops:
        signal = _mux(
            builder,
            selectors[n - 1 - level],
            values[zero],
            values[one],
            flip=flip_root and node == dag.root,
        )
        values[node] = signal
        if isinstance(signal, int) and signal in builder.stride_of:
            builder.pending[signal] = dag.reads.get(node, 0)
    return values


def _finish_fold(
    builder: _Builder,
    selectors: list[list[int | None]],
    dag: _Dag,
    *,
    invert: bool = False,
) -> _Layout:
    """Emit one root, using a self-fed gate for either constant.

    ``invert`` prints ``~root``, the fold being over the complement table:
    the root's last gate is negated, or ``~`` follows a bare rail.
    """
    result = _emit_dag(builder, selectors, dag, flip_root=invert)[dag.root]
    if invert and isinstance(result, int) and result not in builder.stride_of:
        result = builder.invert(result)
    if isinstance(result, str):
        rail = selectors[0][0]
        if rail is None:  # pragma: no cover - every selector has a plain rail
            raise AssertionError("selector has no plain rail")
        result = builder.constant(rail, "X" if (result == "1") ^ invert else "x")
    builder.output(result)
    return builder.layout


def _essential_table(truth_table: str, n: int) -> tuple[list[int], str]:
    """Return the essential inputs (input 0 for a constant) and the table over them."""
    used = essential_inputs(truth_table, n) or [0]
    return used, truth_table if len(used) == n else read_at(truth_table, used, n)


def _projection_wire(truth_table: str, inputs: int) -> str | None:
    """Return the direct wire for a (negated) projection, else ``None``.

    Every port is still drawn -- each is read, so a run still consumes
    the shipped ``inputs`` bits -- but only the essential port's row
    runs on: ``-:`` for a projection, ``-~-:`` for a negated one.  The
    port grid costs n^2 + 3n characters for a projection (88 at n = 8)
    and 130..162 for a negated one; the wire costs 2n, or 2n + 2
    negated (16 and 18 at n = 8).
    """
    used, reduced = _essential_table(truth_table, inputs)
    if len(used) != 1 or reduced not in ("01", "10"):
        return None
    wire = "-:" if reduced == "01" else "-~-:"
    return "\n".join(wire if level == used[0] else "-" for level in range(inputs))


class _FoldAnalysis:
    """Reuse input projection and gate graphs across drawings."""

    def __init__(self) -> None:
        self.essential = cache(_essential_table)
        self.dag = cache(_dag)


def _circuit_diagram_at(
    truth_table: str, limit: int | None, *, analysis: _FoldAnalysis | None = None
) -> str:
    """Render the folded circuit inside an optional gate-column limit."""
    return _circuit_diagram_model(
        truth_table, limit, atomic_mux=True, analysis=analysis
    ).render()


def _circuit_diagram_model(
    truth_table: str,
    limit: int | None,
    *,
    input_order: list[int] | None = None,
    port_inputs: int | None = None,
    invert: bool = False,
    atomic_mux: bool = False,
    analysis: _FoldAnalysis | None = None,
) -> _Layout:
    """Build a Circuit Diagram program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first); the table length implies ``n``.

    The table is folded bottom-up by Shannon expansion (:func:`_mux`): equal
    pairs share their signal, unequal pairs take at most three gates, and
    equal subtables are one node (:func:`_dag`), so construction is O(T)
    gates.

    Width is gate column groups, and a group is reused once its bus is dead.
    Selector rails and shared mux results may be read more than once. A gate
    must sit right of every bus it reads, so the leftmost dead group past
    those buses is the one reused.

    The input rows are drawn first and in input order.
    """
    _validate_truth_table(truth_table)

    builder = _Builder(narrow=limit is not None)
    builder.atomic_mux = atomic_mux
    n = len(truth_table).bit_length() - 1
    order, port_inputs = _resolve_order(input_order, n, port_inputs, "fold")
    # Every input keeps its ``-`` row (the read order), but the fold uses
    # only the essential inputs' rails; an ignored rail drives nothing, as
    # every rail but the first does for a constant table.
    project = _essential_table if analysis is None else analysis.essential
    graph = _dag if analysis is None else analysis.dag
    used, table = project(truth_table, n)
    ports = [builder.input_bus() for _ in range(port_inputs)]
    rails = [ports[order[i]] for i in used]

    dag = graph(table, len(used))
    needed = (
        {
            len(used) - 1 - level
            for level, zero, one, _ in dag.ops
            if (zero <= 1 or one <= 1) and zero != 0 and one != 1
        }
        if atomic_mux
        else dag.needed
    )
    selectors = builder.selectors(rails, needed)
    builder.band_start = builder.next_column
    builder.limit = limit

    _finish_fold(builder, selectors, dag, invert=invert)
    return builder.layout


def _linear_shared_layout(
    table: str,
    inputs: int,
    models: list[_Layout],
    *,
    analysis: _FoldAnalysis | None = None,
    ceiling: int | None = None,
) -> None:
    """Append the natural and complement folds to ``models`` for the race.

    Both are drawn on tracks (:mod:`.tracks`): never larger than the bus
    drawing on any of 278 tables at n=3..6 or 24 structured ones at n=7..10,
    and 3.5x-8x smaller on the latter (n=10 majority: 38,610 -> 8,877 cells).
    A fold whose least possible area exceeds ``ceiling`` is not drawn.
    """
    project = _essential_table if analysis is None else analysis.essential
    graph = _dag if analysis is None else analysis.dag
    used, projected = project(table, inputs)
    # Output polarity: a table costs 3.2x its complement when only the
    # complement is a plain-rail chain (NAND vs AND): fold it, negate the root gate.
    for folded, invert in (
        (projected, False),
        (projected.translate(_COMPLEMENT), True),
    ):
        drawn = track_fold(
            graph(folded, len(used)), used, inputs, invert=invert, ceiling=ceiling
        )
        if drawn is not None:
            models.append(drawn)


def _narrowest_present(*forms: str | None) -> str:
    """Return the narrowest grid among the forms that exist."""
    return narrowest_grid(*(form for form in forms if form is not None))


def _smallest_circuit(
    truth_table: str, inputs: int, *, analysis: _FoldAnalysis | None = None
) -> str:
    """Return the least-area drawing: a fold, balanced AND/OR or a lookup."""
    project = _essential_table if analysis is None else analysis.essential
    used, projected = project(truth_table, inputs)
    lookups: list[FoldedTable | CountedTable | SummedTable | SplitTable] = [
        *folded_tables(projected, used, inputs),
        *split_circuits(projected, used, inputs),
    ]
    counted = counted_lookup(
        InputProjection(len(used), tuple(range(len(used))), projected).weighted()
    )
    # A counter is O(n) rows where the lookup grows with the table; its own
    # table must at least halve to pay for them.
    if (
        counted is not None
        and len(set(counted.weights)) > 1
        and address_bits(counted.weights) < len(used)
    ):
        lookups.append(CountedTable(counted.table, counted.weights, used, inputs))
    summed = signed_sum(projected, len(used)) if len(used) > 1 else None
    if summed is not None and len(summed.outputs) <= len(projected) // 2:
        lookups.append(SummedTable(summed, used, inputs))
    models: list[_Layout] = []
    _linear_shared_layout(
        truth_table,
        inputs,
        models,
        analysis=analysis,
        ceiling=min(map(_layout_area, lookups)),
    )
    # One literal per input: a fold chains n - 1 gates, the tree is
    # ceil(log2 n) levels (n=8 AND 345 -> 165 cells, n=7 260 -> 143).
    if (tree := balanced_and_or(projected, inputs, used)) is not None:
        models.append(tree)
    candidates: list[
        _Layout | FoldedTable | CountedTable | SummedTable | SplitTable
    ] = [
        *models,
        *lookups,
    ]
    least = min(map(_layout_area, candidates))
    ties = (drawing for drawing in candidates if _layout_area(drawing) == least)
    best = min((drawing.render() for drawing in ties), key=len)
    walked = walk_circuit(truth_table, inputs, least)
    if walked is None or _layout_area(walked) >= least:
        return best
    # A walk's rows trim less, so it must not cost characters for its area.
    text = walked.render()
    return text if len(text) < len(best) else best


def circuit_diagram(truth_table: str, width: int | None = None) -> str:
    """Return the default or width-constrained circuit."""
    return _generate_circuit(truth_table, width)


def _generate_circuit(
    truth_table: str, width: int | None = None, *, analysis: _FoldAnalysis | None = None
) -> str:
    """Build a Circuit Diagram program computing the given truth table.

    See :func:`_circuit_diagram_model` for the construction.  ``width`` asks
    for a column count: built once without one, again inside it if too wide
    (:meth:`_Builder._band`); below the banding floor, affine tables use
    native XOR/XNOR chains.
    """
    _validate_truth_table(truth_table)
    inputs = len(truth_table).bit_length() - 1
    if (constant := constant_output(truth_table)) is not None:
        # Input ports are loaded before sources; each isolated dash still reads.
        source = "(" if constant == "0" else ")"
        # The source can end the last port's row: 4n cells against 3(n+1),
        # smaller below three inputs.  A row needs its port, so no narrower.
        if inputs < 3 and (width is None or width >= 4):
            return "-\n" * (inputs - 1) + "-" + source + "-:"
        return "-\n" * inputs + source + "-:"
    # A (negated) projection is one direct wire, not the whole port grid;
    # below the wire's own width the fitted builds below decide as before.
    wire = _projection_wire(truth_table, inputs)
    if wire is not None and (width is None or grid_width(wire) <= width):
        return wire
    from .balance import parity_circuit  # affine helpers import the builder

    parity = parity_circuit(
        truth_table, folded=inputs >= 3 or (width is not None and width < 6)
    )
    if parity is not None:
        return parity
    smallest = _smallest_circuit(truth_table, inputs, analysis=analysis)
    if width is None or grid_width(smallest) <= width:
        return smallest
    flat = _circuit_diagram_at(truth_table, None, analysis=analysis)
    if grid_width(flat) <= width:
        return flat
    banded = _circuit_diagram_at(truth_table, width)
    if grid_width(banded) <= width:
        return banded
    # Below five, next_column >= 1 makes every narrow room test identical.
    # Larger limits must leave room for the output dash and colon too.
    if width > _NARROW_GATE_STRIDE:
        banded = _circuit_diagram_at(truth_table, max(1, width - _OUTPUT_GLYPH_COLUMNS))
    from esolangs.languages.circuit_diagram.generator.balance import (
        affine_circuit,  # circular
    )

    affine = affine_circuit(truth_table, width)
    return _narrowest_present(flat, banded, affine)


def _balance(table: str) -> str:
    """Defer to the ``balance`` submodule, which imports this one."""
    from esolangs.languages.circuit_diagram.generator.balance import (
        balance_circuit_diagram,  # circular
    )

    return balance_circuit_diagram(table)


def circuit_diagram_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table)
    return circuit_diagram(request.table, request.width)
