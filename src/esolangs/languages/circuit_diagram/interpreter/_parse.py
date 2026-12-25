"""Circuit Diagram parsing: the character grid into wirings and gates."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
from typing import Final, Literal, cast

from esolangs.languages.circuit_diagram.interpreter._definitions import (
    split_definitions,
)
from esolangs.languages.circuit_diagram.interpreter._functions import (
    _evaluate_function,
)
from esolangs.languages.circuit_diagram.interpreter._hints import Hint

type _Definitions = Mapping[str, tuple[str, ...]]


def _width_integer(text: str) -> int:
    """Return an ASCII decimal width without Python's literal-digit limit."""
    value = 0
    for digit in text:
        value = value * 10 + ord(digit) - ord("0")
    return value


def _split_definitions(code: list[str]) -> tuple[list[str], _Definitions]:
    return split_definitions(code, _GATES | {_CLOCK}, (_SPLIT, _COMBINE, _REMOVE))


# Wire characters, and the directions each one accepts a connection from.
# A direction is (d_row, d_col) pointing *out* of the cell, rows growing
# downward, so "up" is a negative row step.
_UP = (-1, 0)
_DOWN = (1, 0)
_LEFT = (0, -1)
_RIGHT = (0, 1)
_UP_LEFT = (-1, -1)
_UP_RIGHT = (-1, 1)
_DOWN_LEFT = (1, -1)
_DOWN_RIGHT = (1, 1)

_DIAGONALS = (_UP_LEFT, _UP_RIGHT, _DOWN_LEFT, _DOWN_RIGHT)
_ORTHOGONALS = (_UP, _DOWN, _LEFT, _RIGHT)
_ALL_DIRECTIONS = _ORTHOGONALS + _DIAGONALS

# Which directions each wire character reaches in.  ``.`` reaches every
# neighbour; the rest reach only along their own shape.  ``=`` is absent
# because it is not a wiring member at all -- it passes a connection
# through to the far side (see ``_through``).
_WIRE_DIRECTIONS = {
    "-": (_LEFT, _RIGHT),
    "|": (_UP, _DOWN),
    "/": (_UP_RIGHT, _DOWN_LEFT),
    "\\": (_UP_LEFT, _DOWN_RIGHT),
    ".": _ALL_DIRECTIONS,
}

#: A numeric or symbolic width label, including sums such as ``n+m``.
_LABEL_RUN = re.compile(r"[A-Za-z0-9]+(?:\+[A-Za-z0-9]+)*")
_LABEL_NAME = re.compile(r"[A-Za-z]+")

#: The wire cells ``_build_wirings`` hunts for, so that it need not visit the
#: blanks -- which are most of a diagram.
_WIRE_CELL = re.compile(r"[-|/\\.]")

#: Every cell that neither is a wire nor passes one on.
_NO_WIRE = re.compile(r"[^-|/\\.=]")

_WIRES = frozenset(_WIRE_DIRECTIONS)
_CROSSOVER = "="

# Gates, mapped to the number of input wirings each takes.  The logic
# gates are a closed alphabet -- the six binary ones and the inverter --
# so naming them lets the checker see _apply_gate handles every one.
_LogicGate = Literal["a", "A", "o", "O", "x", "X", "~"]

# Typed rather than bare frozensets of str, so that testing a grid
# character for membership narrows it to the gate alphabet the _Gate
# constructor and _apply_gate expect.
_BINARY_GATES: frozenset[_LogicGate] = frozenset(("a", "A", "o", "O", "x", "X"))
_GATES: frozenset[_LogicGate] = _BINARY_GATES | frozenset(("~",))

# The splitter and combiner.  Both are gate-like: they read on the left and
# drive on the right, but they rearrange wire counts rather than compute.
_SPLIT: Final = "<"
_COMBINE: Final = ">"

_OUTPUT: Final = ":"
_ZERO: Final = "("
_ONE: Final = ")"
_CLOCK: Final = "t"
#: The one-character glyphs a label match can collide with.
_SYMBOLS: frozenset[str] = _GATES | frozenset((_CLOCK,))
_REMOVE: Final = "%"

# What a _Gate's built-in ``kind`` may be.  Named functions are cast at
# their parser boundary and carry a non-None ``body``.
_GateKind = _LogicGate | Literal["<", ">", "%", ":", "(", ")", "t"]

# Typed so membership narrows a parsed character to a built-in gate kind.
_MOVERS: frozenset[Literal["<", ">", "%", ":", "(", ")", "t"]] = frozenset(
    ("<", ">", "%", ":", "(", ")", "t")
)

#: The gate-like cells ``_build_gates`` hunts for, the counterpart of
#: ``_WIRE_CELL``.  Built from the alphabets rather than spelled again, so a
#: new gate character cannot be added without this finding it.
_GATE_CELL = re.compile(f"[{re.escape(''.join(sorted(_GATES | _MOVERS)))}]")

#: Every character a program may hold: the wires and their crossover, the
#: gates and movers, width-label characters, and the blank.
#: ``_check_characters`` asks a row what it holds that this does not, which
#: is one set operation rather than a step per cell.
_LEGAL: frozenset[str] = (
    _WIRES
    | frozenset(_CROSSOVER)
    | _GATES
    | _MOVERS
    | frozenset("0123456789+ ")
    | frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
)

# Braces are consumed before grid validation; ``?`` is legal only inside
# the built-in definitions, which are discarded in favour of their primitives.
_OUT_OF_SCOPE = {
    "{": "user-defined functions",
    "}": "user-defined functions",
    "?": "the splitter/combiner primitive '?'",
}


@dataclass(frozen=True, slots=True, init=False, eq=False, repr=False)
class _Grid:
    """The program text as a rectangular character grid."""

    rows: tuple[str, ...]
    width: int
    height: int

    def __init__(self, code: list[str]) -> None:
        """Store code padded to a common width."""
        rows = [line.rstrip("\n") for line in code]
        width = max(map(len, rows), default=0)
        object.__setattr__(self, "width", width)
        object.__setattr__(self, "rows", tuple(row.ljust(width) for row in rows))
        object.__setattr__(self, "height", len(rows))

    def at(self, row: int, col: int) -> str:
        """Return the character at ``(row, col)``, or a space when off-grid."""
        if 0 <= row < self.height and 0 <= col < self.width:
            return self.rows[row][col]
        return " "


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _Wiring:
    """One group of mutually connected wires.

    ``cells`` and ``width`` (1 unless labelled); the value lives in the
    machine's state, indexed by position.
    """

    cells: frozenset[tuple[int, int]]
    # The parser resolves widths before publishing the topology.
    width: int = 1
    labelled: bool = False


class _Connections:
    """The connection graph derived from a grid's wire characters.

    Connections are mutual; ``=`` passes a connection through, repeating
    across a chain.
    """

    def __init__(self, grid: _Grid) -> None:
        """Build the connection graph for ``grid``."""
        self.grid = grid

    def reaches(self, row: int, col: int, direction: tuple[int, int]) -> bool:
        """Return whether the wire at ``(row, col)`` extends in ``direction``."""
        char = self.grid.at(row, col)
        directions = _WIRE_DIRECTIONS.get(char)
        return directions is not None and direction in directions

    def through(
        self, row: int, col: int, direction: tuple[int, int]
    ) -> tuple[int, int] | None:
        """Follow ``direction`` from ``(row, col)``, crossing any ``=`` chain.

        Returns the first non-crossover cell, or ``None`` off the grid.
        """
        d_row, d_col = direction
        n_row, n_col = row + d_row, col + d_col
        # The loop needs no bounds check of its own: ``at`` reads off-grid as
        # a space, which is never the crossover, so walking past the edge
        # ends it.  The check below then rejects the off-grid cell it landed
        # on -- one guard covering both the stepped and the hopped case.
        while self.grid.at(n_row, n_col) == _CROSSOVER:
            n_row, n_col = n_row + d_row, n_col + d_col
        if not (0 <= n_row < self.grid.height and 0 <= n_col < self.grid.width):
            return None
        return n_row, n_col

    def neighbours(self, row: int, col: int) -> list[tuple[int, int]]:
        """Return the wire cells mutually connected to the wire at ``(row, col)``."""
        # The cell's own directions, read once.  Asking ``reaches`` per
        # direction fetched and classified the *same* character eight times
        # over, and then skipped six of them: a ``-`` reaches in two.
        #
        # Iterating them rather than ``_ALL_DIRECTIONS`` reorders the result.
        # That is safe precisely here: the one caller is the flood fill in
        # ``_build_wirings``, which pushes them on a stack and collects a
        # set, so the group it ends with does not depend on the order it
        # walked.  A caller that cared would have to filter _ALL_DIRECTIONS.
        directions = _WIRE_DIRECTIONS.get(self.grid.at(row, col))
        if directions is None:  # pragma: no cover - callers pass wire cells
            # Unreachable from ``_build_wirings``, which seeds from the wire
            # pattern and extends only to cells that reached back.  Kept
            # because a non-wire cell is a sensible question with a sensible
            # answer, and the alternative is a KeyError from a lookup.
            return []
        found = []
        grid = self.grid
        # Ordinary links need one target lookup; only crossovers need a walk.
        # The native dense bundle control fell from 19.0s to 16.8s.
        for direction in directions:
            d_row, d_col = direction
            n_row, n_col = row + d_row, col + d_col
            char = grid.at(n_row, n_col)
            if char == _CROSSOVER:
                target = self.through(row, col, direction)
                if target is None:
                    continue
                n_row, n_col = target
                char = grid.at(n_row, n_col)
            if (-d_row, -d_col) in _WIRE_DIRECTIONS.get(char, ()):
                found.append((n_row, n_col))
        return found


def _wire_groups(rows: tuple[str, ...]) -> tuple[frozenset[tuple[int, int]], ...]:
    """Group every wire cell into maximal connected components."""
    links = _Connections(_Grid(list(rows)))
    seen: set[tuple[int, int]] = set()
    groups = []
    for row, line in enumerate(rows):
        for match in _WIRE_CELL.finditer(line):
            if (row, match.start()) in seen:
                continue
            stack = [(row, match.start())]
            group: set[tuple[int, int]] = set()
            while stack:
                cell = stack.pop()
                if cell in group:
                    continue
                group.add(cell)
                stack.extend(links.neighbours(*cell))
            seen |= group
            groups.append(frozenset(group))
    return tuple(groups)


#: Cells of a drawing whose wires are remembered: a body is drawn anew at every
#: width, and only its digits change (random n=12: 1,364 widths of one body).
_SMALL_DRAWING = 4096
_small_groups = lru_cache(maxsize=64)(_wire_groups)


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _Gate:
    """A gate with its ports in top-to-bottom order."""

    kind: _GateKind
    row: int
    col: int
    inputs: tuple[_Wiring, ...]
    outputs: tuple[_Wiring, ...]
    body: tuple[str, ...] | None
    definitions: _Definitions


class _Parser:
    """Turns a grid into wirings and the gates that join them."""

    def __init__(self, grid: _Grid, definitions: _Definitions | None = None) -> None:
        """Parse ``grid`` into ``wirings`` and ``gates``."""
        self.grid = grid
        self.definitions: _Definitions = MappingProxyType(dict(definitions or {}))
        self.links = _Connections(grid)
        self._check_characters()
        self.wirings = self._build_wirings()
        # Which wiring owns each cell.  Built with the wirings because both
        # the labels and every gate port ask the question by cell.
        self._by_cell = {
            cell: wiring for wiring in self.wirings for cell in wiring.cells
        }
        self._symbols: dict[str, list[_Wiring]] = {}
        self._expressions: list[tuple[_Wiring, tuple[str | int, ...]]] = []
        self._label_widths()
        self.gates = self._build_gates()
        self._check_widths()

    def _check_characters(self) -> None:
        """Reject characters that are unknown or out of scope."""
        self._check_unknown_characters()
        self._check_label_names()

    def _check_unknown_characters(self) -> None:
        """Reject any character outside the legal alphabet, naming the first."""
        # A row at a time, by set difference.  Every character is legal or
        # the program is rejected, so the common case is "this row holds
        # nothing new", which a set answers at C speed; only a row that
        # fails is walked cell by cell to name the offender.  Walking all of
        # them in Python cost a step per cell of an 8 MB grid.
        for row, line in enumerate(self.grid.rows):
            unknown = set(line) - _LEGAL
            if not unknown:
                continue
            # The leftmost offender, which is the one the cell-by-cell walk
            # would have reached first.  Asked for directly because every
            # path below raises: a loop looking for it could never finish.
            col = min(line.index(char) for char in unknown)
            char = line[col]
            if char in _OUT_OF_SCOPE:
                raise Hint.SUPPORTED_GATES.error(
                    f"{_OUT_OF_SCOPE[char]} is out of scope: {char!r} at ({col}, {row})"
                )
            raise Hint.SYMBOL.error(f"unknown character {char!r} at ({col}, {row})")

    def _check_label_names(self) -> None:
        """Reject label names that are neither functions nor wire labels."""
        for row, line in enumerate(self.grid.rows):
            for match in _LABEL_NAME.finditer(line):
                text = match.group()
                if text in self.definitions:
                    continue
                if text in _SYMBOLS:
                    continue
                expression = next(
                    (
                        candidate
                        for candidate in _LABEL_RUN.finditer(line)
                        if candidate.start() <= match.start()
                        and candidate.end() >= match.end()
                    ),
                    None,
                )
                if (
                    expression is not None
                    and self.grid.at(row, expression.start() - 1) in _WIRES
                    and self.grid.at(row, expression.end()) in _WIRES
                ):
                    continue
                raise Hint.FUNCTION_OR_WIDTH.error(
                    f"unknown function or wire label {text!r} "
                    f"at ({match.start()}, {row})"
                )

    def _build_wirings(self) -> list[_Wiring]:
        """Return an unlabelled wiring for each group of connected wires."""
        grid = self.grid
        small = grid.width * grid.height <= _SMALL_DRAWING
        groups = (_small_groups if small else _wire_groups)(
            tuple(_NO_WIRE.sub(" ", row) for row in grid.rows)
        )
        return [_Wiring(group) for group in groups]

    def _wiring_at(self, cell: tuple[int, int]) -> _Wiring | None:
        """Return the wiring covering ``cell``, if any.

        A cell-keyed index; scanning every wiring was O(gates * wirings).
        """
        return self._by_cell.get(cell)

    def _label_widths(self) -> None:
        """Apply every numeric or symbolic label to the wiring it annotates.

        The label splits a wire visually, so it joins the two sides and
        fixes their width; a sum spelling (``-1+2-``) totals.
        """
        # Over the row's own string.  The rows are already padded to the
        # grid's width, so indexing one is what ``at`` does with two bounds
        # checks and a call; walking every cell that way, three times per
        # cell and once more per label character, was the largest single
        # cost in loading a program.
        for row, line in enumerate(self.grid.rows):
            for match in _LABEL_RUN.finditer(line):
                text = match.group()
                start, col = match.start(), match.end()
                if text in self.definitions:
                    continue
                if text in _SYMBOLS:
                    continue
                if (
                    self.grid.at(row, start - 1) not in _WIRES
                    or self.grid.at(row, col) not in _WIRES
                ):
                    if text[0].isdigit():
                        raise Hint.WIRE_LABEL.error(
                            f"wire label at ({start}, {row}) annotates no wire"
                        )
                    continue  # pragma: no cover - validation rejects this label
                terms, width = self._label_terms(text, start, row)
                merged = self._apply_label(start, col, row, width)
                if len(terms) == 1 and isinstance(terms[0], str):
                    self._symbols.setdefault(terms[0], []).append(merged)
                elif width is None:
                    self._expressions.append((merged, terms))

    @staticmethod
    def _label_terms(
        text: str, start: int, row: int
    ) -> tuple[tuple[str | int, ...], int | None]:
        """Split a label into terms and total its width, when fully numeric."""
        terms: tuple[str | int, ...] = tuple(
            _width_integer(part) if part.isdigit() else part for part in text.split("+")
        )
        width = (
            sum(term for term in terms if isinstance(term, int))
            if all(isinstance(term, int) for term in terms)
            else None
        )
        if width is not None and width < 1:
            raise Hint.POSITIVE_WIDTH.error(
                f"wire label {text!r} at ({start}, {row}) must be positive"
            )
        return terms, width

    def _apply_label(
        self, start: int, end: int, row: int, width: int | None
    ) -> _Wiring:
        """Join the wirings flanking a label and fix their common width."""
        flanking = []
        for cell in ((row, start - 1), (row, end)):
            wiring = self._wiring_at(cell)
            if wiring is not None and wiring not in flanking:  # pragma: no branch
                flanking.append(wiring)
        if not flanking:  # pragma: no cover - both flanks were checked above
            raise Hint.WIRE_LABEL.error(
                f"wire label at ({start}, {row}) annotates no wire"
            )

        merged = _Wiring(
            frozenset().union(*(w.cells for w in flanking)),
            width if width is not None else flanking[0].width,
            width is not None or any(w.labelled for w in flanking),
        )
        for wiring in flanking:
            if width is not None and wiring.labelled and wiring.width != width:
                raise Hint.WIRE_WIDTH.error(
                    f"inconsistent wire labels at ({start}, {row}): "
                    f"{wiring.width} and {width}"
                )
            self.wirings.remove(wiring)
        self.wirings.append(merged)
        # The cell index follows the merge.  Every cell of a wiring that just
        # went is a cell of ``merged``, so re-pointing ``merged``'s own cells
        # covers all of them -- and missing this left ``_wiring_at`` handing
        # back wirings that were no longer in the list at all.
        for cell in merged.cells:
            self._by_cell[cell] = merged
        return merged

    def _ports(
        self,
        row: int,
        col: int,
        side: int,
        offsets: tuple[int, ...] = (-1, 0, 1),
    ) -> list[_Wiring]:
        """Return the wirings touching one side of a gate, one per port.

        ``side`` is -1 for inputs, 1 for outputs; ``offsets`` narrows the
        three neighbours (a splitter's outputs, a ``~``'s input).  A wiring
        counts only when it reaches back, ordered top to bottom.  Ports are
        counted per *cell*, since one wiring may feed both inputs; only the
        crossover walk can land two directions on one cell, deduplicated.
        """
        found: list[_Wiring] = []
        seen: set[tuple[int, int]] = set()
        for d_row in offsets:
            cell = self.links.through(row, col, (d_row, side))
            if cell is None or cell in seen:
                continue
            if not self.links.reaches(cell[0], cell[1], (-d_row, -side)):
                continue
            wiring = self._wiring_at(cell)
            # A cell that both links to and back from here is part of a
            # wiring by construction, so this always takes.
            if wiring is not None:  # pragma: no branch
                seen.add(cell)
                found.append(wiring)
        return found

    def _build_gates(self) -> list[_Gate]:
        """Bind every gate's input and output wirings.

        A wiring may not touch both a gate's inputs and its output, so a
        cell already on the output side is dropped from the inputs.  ``<``
        drives its two diagonals only; its straight-ahead neighbour belongs
        to the wiring feeding it.
        """
        gates = []
        for row, line in enumerate(self.grid.rows):
            candidates, labels = self._row_gate_candidates(row, line)
            for col, end, char, body in sorted(candidates):
                if any(col in label for label in labels):
                    continue
                gates.append(self._bind_gate(row, col, end, char, body))
        return gates

    def _row_gate_candidates(
        self, row: int, line: str
    ) -> tuple[list[tuple[int, int, str, tuple[str, ...] | None]], list[range]]:
        """Collect one row's gate candidates and the label spans to skip."""
        functions = [
            match
            for match in _LABEL_NAME.finditer(line)
            if match.group() in self.definitions
        ]
        labels = [
            range(match.start(), match.end())
            for match in _LABEL_RUN.finditer(line)
            if match.group() not in self.definitions
            if self.grid.at(row, match.start() - 1) in _WIRES
            and self.grid.at(row, match.end()) in _WIRES
            and match.group() not in _SYMBOLS
        ]
        builtins = [
            match
            for match in _GATE_CELL.finditer(line)
            if not any(
                match.start() in range(function.start(), function.end())
                for function in functions
            )
        ]
        candidates: list[tuple[int, int, str, tuple[str, ...] | None]] = [
            (match.start(), match.end(), match.group(), None) for match in builtins
        ] + [
            (
                match.start(),
                match.end(),
                match.group(),
                self.definitions[match.group()],
            )
            for match in functions
        ]
        return candidates, labels

    def _gate_ports(
        self, row: int, col: int, end: int, char: str
    ) -> tuple[list[_Wiring], list[_Wiring]]:
        """Return the ``(inputs, outputs)`` wirings for one gate character."""
        if char == _OUTPUT:
            outputs: list[_Wiring] = []
        elif char == _SPLIT:
            outputs = self._ports(row, col, 1, offsets=(-1, 1))
        elif char in (_ZERO, _ONE, _CLOCK):
            outputs = self._ports(row, col, 1, offsets=(0,))
        else:
            outputs = self._ports(row, end - 1, 1)
        incoming = [] if char in (_ZERO, _ONE, _CLOCK) else self._ports(row, col, -1)
        return incoming, outputs

    def _bind_gate(
        self,
        row: int,
        col: int,
        end: int,
        char: str,
        body: tuple[str, ...] | None,
    ) -> _Gate:
        """Bind one gate candidate's ports and check its shape."""
        # A built-in gate or mover, or a function name.
        kind = cast(_GateKind, char)
        incoming, outputs = self._gate_ports(row, col, end, char)
        if char == _OUTPUT and self.grid.at(row, col - 1) != "-":
            raise Hint.OUTPUT_WIRE.error(
                f"':' at ({col}, {row}) requires '-' directly to its left"
            )
        if char == "~" and len(incoming) > 1:
            # NOT prefers the level input when other ports touch it (the
            # spec's sample is ``.~.``), so a diagonal neighbour is
            # some other wiring routed past the gate, not an input.
            level = self._ports(row, col, -1, offsets=(0,))
            if len(level) == 1:
                incoming = level
        if any(wiring in outputs for wiring in incoming):
            raise ValueError("wiring feeds both input and output of a gate")
        gate = _Gate(
            kind, row, col, tuple(incoming), tuple(outputs), body, self.definitions
        )
        self._check_arity(gate)
        return gate

    def _check_arity(self, gate: _Gate) -> None:
        """Reject a gate whose port count the spec does not allow."""
        if gate.kind in (_ZERO, _ONE, _CLOCK):
            wanted_in = 0
        elif gate.body is not None:
            wanted_in = sum(line.lstrip().startswith("-") for line in gate.body)
        elif gate.kind in ("~", _SPLIT, _OUTPUT):
            wanted_in = 1
        else:
            wanted_in = 2
        if len(gate.inputs) != wanted_in:
            raise Hint.INPUT_PORTS.error(
                f"{gate.kind!r} at ({gate.col}, {gate.row}) takes {wanted_in} "
                f"input(s), found {len(gate.inputs)}"
            )
        # An output sinks its wire and drives nothing, so the out-port count
        # below does not apply to it.  Parsing checks every gate, this one
        # included, so the return is taken by any program with an output.
        if gate.kind == _OUTPUT:
            return
        wanted_out = 2 if gate.kind == _SPLIT else 1
        if len(gate.outputs) != wanted_out:
            raise Hint.OUTPUT_PORTS.error(
                f"{gate.kind!r} at ({gate.col}, {gate.row}) drives {wanted_out} "
                f"output(s), found {len(gate.outputs)}"
            )

    def _check_widths(self) -> None:
        """Propagate multi-wire widths through the gates, checking consistency.

        Gates collapse to one wire, ``~`` preserves, ``<`` halves (rounding
        down to the upper output), ``>`` sums; iterated to a fixed point.
        """
        for _ in range(len(self.wirings) + 1):
            changed = self._equate_symbols()
            for gate in self.gates:
                for wiring, width in self._implied_widths(gate):
                    if wiring.width == width:
                        continue
                    if wiring.labelled:
                        raise Hint.GATE_WIDTH.error(
                            f"{gate.kind!r} at ({gate.col}, {gate.row}) implies "
                            f"{width} wire(s) for a wiring labelled "
                            f"{wiring.width}"
                        )
                    object.__setattr__(wiring, "width", width)
                    changed = True
            if not changed:
                for gate in self.gates:
                    if gate.kind == _SPLIT and gate.inputs[0].width < 2:
                        raise ValueError("split creates an empty output bundle")
                return
        # Each pass fixes at least one wiring's width or stops, so the
        # fixpoint is reached within one pass per wiring; this catches a
        # flow that somehow cycles rather than letting it spin.
        raise Hint.SETTLED_WIDTHS.error(  # pragma: no cover - widths always settle
            "multi-wire widths do not settle"
        )

    def _equate_symbols(self) -> bool:
        """Give every occurrence of a letter label the same width."""
        changed = False
        widths: dict[str, int] = {
            term: 1
            for _, terms in self._expressions
            for term in terms
            if isinstance(term, str)
        }
        for name, labelled in self._symbols.items():
            wirings = {
                self._wiring_at(next(iter(old.cells))) or old for old in labelled
            }
            fixed = {w.width for w in wirings if w.labelled}
            if len(fixed) > 1:
                width_text = ", ".join(str(width) for width in sorted(fixed))
                raise Hint.SYMBOLIC_WIDTH.error(
                    f"wire label {name!r} has inconsistent widths: {width_text}"
                )
            width = next(iter(fixed), max(w.width for w in wirings))
            widths[name] = width
            for wiring in wirings:
                if wiring.width != width:
                    object.__setattr__(wiring, "width", width)
                    changed = True
        for old, terms in self._expressions:
            wiring = self._wiring_at(next(iter(old.cells))) or old
            width = sum(
                term if isinstance(term, int) else widths[term] for term in terms
            )
            if wiring.labelled and wiring.width != width:
                raise Hint.LABEL_WIDTH.error(
                    f"symbolic wire label implies {width} wire(s) for a wiring "
                    f"labelled {wiring.width}"
                )
            if wiring.width != width:
                object.__setattr__(wiring, "width", width)
                changed = True
        return changed

    def _implied_widths(self, gate: _Gate) -> list[tuple[_Wiring, int]]:
        """Return the widths ``gate`` forces on its output wirings."""
        if gate.kind in (_OUTPUT, _ZERO, _ONE):
            return []
        if gate.kind == _CLOCK:
            return [(gate.outputs[0], 32)]
        if gate.kind == "~":
            return [(gate.outputs[0], gate.inputs[0].width)]
        if gate.kind == _SPLIT:
            total = gate.inputs[0].width
            upper = total // 2
            return [
                (gate.outputs[0], max(upper, 1)),
                (gate.outputs[1], max(total - upper, 1)),
            ]
        if gate.kind == _COMBINE:
            total = gate.inputs[0].width + gate.inputs[1].width
            return [(gate.outputs[0], total)]
        if gate.kind == _REMOVE:
            total = gate.inputs[1].width - gate.inputs[0].width
            if total < 1:
                raise Hint.OUTPUT_SLICE.error(
                    f"'%' at ({gate.col}, {gate.row}) removes every output wire"
                )
            return [(gate.outputs[0], total)]
        if gate.body is not None:
            inputs = tuple((0,) * wiring.width for wiring in gate.inputs)
            return [
                (gate.outputs[0], len(_evaluate_function(gate, inputs, type_only=True)))
            ]
        return [(gate.outputs[0], 1)]
