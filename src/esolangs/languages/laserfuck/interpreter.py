r"""Interpreter for LaserFuck.

Syntax and execution:
    A laser starts at ``o`` with a random heading.  ``>``/``<``/``+``/``-``/
    ``,`` work a brainfuck tape, ``\`` and ``/`` reflect, ``_``/``|`` reflect
    always and ``(``/``)`` only when the cell is nonzero, ``^v{}`` set the
    heading, ``#`` skips, ``x`` deletes the laser, ``*`` splits it
    perpendicular at random.  When no lasers remain the tape is printed:
    decimal by default (a newline between values, none trailing), byte mode
    (no separators) when the first grid cell is ``\xff``; negative cells are
    excluded.  Cells are signed 32-bit values.  The
    initial heading and every ``*`` split are drawn from ``rng``, so one argument
    makes a run reproducible; ``None`` draws for real, as the cross-check does.

Input/output:
    ``,`` reads the next Unicode character code, including newlines, and
    raises at EOF.

Errors:
    InputExhaustedError: ``,`` at EOF.
    HaltError: byte mode reaching a cell above 0x10FFFF.

Decisions:
    * "Used cells" are the cells a command wrote.
    * Ragged rows pad with spaces to a rectangle.
    * A grid with a second ``o`` halts before any laser moves, printing
      nothing (every example has one start).
    * Writes wrap in two's-complement order.
    * The spec leaves input representation unspecified; ``,`` reads a
      Unicode character code.
    * Decimal mode puts one newline between values and none after the last.
    * The tape is printed only when the lasers run out, so a ``,`` at EOF
      prints nothing; the page's cat stops on a supplied NUL.
    * A laser that leaves the grid is deleted, as at ``x``.
    * All lasers share one tape and pointer; each live laser moves one step
      in turn, and a split's new laser joins the end of the order.
    * ``_`` reverses only vertical lasers and ``|`` only horizontal ones;
      others pass, as at ``(``/``)`` on a zero cell.
"""

from collections.abc import Mapping
from functools import partial
from typing import Any, NamedTuple, cast

from esolangs.exceptions import HaltError
from esolangs.languages.laserfuck.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.persistent import (
    Chunked,
    append,
    chunked,
    flatten,
    get,
    length,
    prepend,
    put,
)
from esolangs.runtime.randomness import Randomness, draw

#: One instant of a run: ``(tape, ptr, lsrs, ind, jmp, pos)`` -- the cells
#: with their touched flags, the cell pointer, the live beams as
#: ``(row, col, heading)`` triples, which beam moves next, whether the
#: previous cell was a ``#``, and where the active beam now sits.
#:
#: The beams are the reason this is a list rather than a position: ``*``
#: appends one and ``x`` removes one, so the round-robin index has to
#: survive a store that grows and shrinks under it.
#:
#: The grid is not here -- LaserFuck never writes to its own text -- so a
#: step is handed it rather than carrying it.
type _Beams = tuple[tuple[int, int, int], ...]
type _Tape = Chunked[tuple[int, int]]
type _State = tuple[_Tape, int, _Beams, int, frozenset[int], tuple[int, int, int]]

#: One instant as the all-outcomes search sees it: ``_State`` without the
#: reported position, and with ``None`` beams standing for a laser whose
#: heading has not been drawn yet.
type _BranchState = tuple[_Tape, int, _Beams | None, int, frozenset[int]]

#: The position handed to a transition during a branching search.  Every
#: caller strips the result's copy, so the value only has to be constant.
_NO_POS = (0, 0, 0)

_CELL_BITS = 32
_CELL_MODULUS = 1 << _CELL_BITS
_CELL_SIGN = 1 << (_CELL_BITS - 1)

#: Beam headings: 0=up, 1=down, 2=left, 3=right.
_UP, _DOWN, _LEFT, _RIGHT = range(4)

#: Row/col deltas per heading, in the order above.
_DELTAS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _cell_value(value: int) -> int:
    """Return ``value`` in the tape's signed 32-bit range.

    The source fixes the cell width but not overflow; two's-complement wrap
    is the representation-preserving behaviour for a signed fixed-width cell.
    """
    return (value + _CELL_SIGN) % _CELL_MODULUS - _CELL_SIGN


def _strip_pos(state: _State) -> _BranchState:
    """Drop the reported position from a transition's result."""
    tape, ptr, lsrs, ind, jmp, _pos = state
    return (tape, ptr, lsrs, ind, jmp)


def _write(tape: _Tape, ptr: int, value: int, touched: int) -> _Tape:
    """Return ``tape`` with the cell at ``ptr`` set and marked."""
    return put(tape, ptr, (_cell_value(value), touched))


def _move(row: int, col: int, d: int) -> tuple[int, int]:
    """Move without folding a skipped edge back into the grid."""
    delta = _DELTAS[d]
    return (row + delta[0], col + delta[1])


def _mirror_slash(d: int) -> int:
    """Reflect heading ``d`` off a ``/`` mirror (up<->right, down<->left)."""
    return 3 - d


def _mirror_backslash(d: int) -> int:
    r"""Reflect heading ``d`` off a ``\`` mirror (up<->left, down<->right)."""
    return (d + 2) % 4


def _flip_vertical(d: int) -> int:
    """Reverse a vertical heading (up<->down)."""
    return 1 - d


def _flip_horizontal(d: int) -> int:
    """Reverse a horizontal heading (left<->right)."""
    return 5 - d


def _split_heading(d: int, split: int) -> int:
    """Return the heading perpendicular to ``d``, chosen by ``split``."""
    return 2 * (1 - d // 2) + split


def _advance(
    state: _State,
    op: str,
    row: int,
    col: int,
    d: int,
    byte: int | None = None,
    split: int = 0,
) -> _State:
    """Return the state after the active beam executes ``op``.

    Pure; ``,``'s byte arrives as ``byte`` and ``*``'s coin as ``split``.
    ``x`` renormalises the index rather than advancing it.  ``pos`` is
    carried through untouched: it is the position reported for this step,
    recorded at the arrival heading.
    """
    tape, ptr, lsrs, ind, jmp, pos = state

    if op == ">":
        ptr += 1
        if ptr == length(tape):
            tape = append(tape, (0, 0))
    elif op == "<":
        if ptr > 0:
            ptr -= 1
        else:
            tape = prepend(tape, (0, 0))
    elif op == ",":
        tape = _write(tape, ptr, byte if byte is not None else 0, 1)
    elif op == "x":
        jmp = frozenset(i - (i > ind) for i in jmp if i != ind)
        lsrs = (*lsrs[:ind], *lsrs[ind + 1 :])
        if lsrs:
            ind %= len(lsrs)
        return (tape, ptr, lsrs, ind, jmp, pos)
    elif op == "*":
        lsrs = (*lsrs, (row, col, _split_heading(d, split)))
    elif op in "_(":
        if _UP <= d <= _DOWN and (get(tape, ptr)[0] != 0 or op == "_"):
            d = _flip_vertical(d)
    elif op in "|)":
        if _LEFT <= d <= _RIGHT and (get(tape, ptr)[0] != 0 or op == "|"):
            d = _flip_horizontal(d)
    elif op == "/":
        d = _mirror_slash(d)
    elif op in "^v{}":
        d = "^v{}".find(op)
    elif op == "\\":
        d = _mirror_backslash(d)
    elif op == "+":
        tape = _write(tape, ptr, get(tape, ptr)[0] + 1, 1)
    elif op == "-":
        tape = _write(tape, ptr, get(tape, ptr)[0] - 1, 1)
    elif op == "#":
        jmp = jmp | {ind}

    lsrs = (*lsrs[:ind], (row, col, d), *lsrs[ind + 1 :])
    return (tape, ptr, lsrs, (ind + 1) % len(lsrs), jmp, pos)


_WORKSPACE_MODEL = WorkspaceModel(
    "laserfuck-v2",
    (
        "pointer",
        "tape",
        "jumps",
        "beam_cursor",
        "beams",
        "input_cursor",
        "input_reads",
        "random_draws",
        "second_start",
        "dumped",
    ),
)


class _GridImage(NamedTuple):
    rows: tuple[tuple[str, ...], ...]
    start: tuple[int, int] | None
    second_start: bool


def _prepare_grid(code: list[str]) -> _GridImage:
    width = max(map(len, code), default=0)
    rows = tuple(tuple(line.ljust(width)) for line in code)
    start = None
    for row, line in enumerate(rows):
        for col, cell in enumerate(line):
            if cell == "o":
                if start is not None:
                    return _GridImage(rows, start, second_start=True)
                start = (row, col)
    return _GridImage(rows, start, second_start=False)


class _Machine:
    """A LaserFuck run: the grid, the live lasers, and the tape."""

    #: Whether the tape is written on the step *after* the halt.  It
    #: belongs to the language, not to whoever is stepping it: ``run`` ends
    #: its loop with one more ``step()``, so a caller who stops at
    #: ``halted`` has driven the program correctly and still holds none of
    #: its output.
    #:
    #: The dump lives on the machine rather than in ``run`` because the VM
    #: adapter used to replicate it and drifted: its copy fired on ``not
    #: lsrs`` where ``run`` fires on ``halted``, so a program stopped by a
    #: second start marker printed under one and not the other.
    completion = CAPABILITIES.completion

    def __init__(
        self,
        code: list[str] | _GridImage,
        io: IO,
        rng: Randomness | None = None,
    ) -> None:
        """Start a laser at ``o``, drawing its heading from ``rng``.

        ``rng`` is the whole source of chance; ``None`` draws for real.
        There is no ``heading`` argument: a source answering the first draw
        does that job and the splits' too.
        """
        self.io = io
        self._rng = rng
        self._input_reads = 0
        self._draws = 0
        image = code if isinstance(code, _GridImage) else _prepare_grid(code)
        self.text = image.rows
        self.rows = len(self.text)

        self.ptr = 0
        self.tape: _Tape = chunked(((0, 0),))  # value, touched
        self.jmp: frozenset[int] = frozenset()
        self.ind = 0
        self.pos = (0, 0, 0)
        self._second_start = False
        self._dumped = False
        self._dump_prefix = 0
        self._writer = _BufferedOutput()
        #: No step yet: only then is the drawn heading still a branch point.
        self._fresh = True
        #: Where the ``o`` marker sits, kept so a branching search can place
        #: the beam itself under each of the four headings.
        self.start = (0, 0)

        # Beams are held as the tuples ``_Beams`` is made of, not as
        # lists.  The list store meant ``_state`` rebuilt every beam as a
        # tuple and ``_restore`` rebuilt every one back as a list, once
        # per step each -- a measured 46% of a run over a long generated
        # program -- to hold a value nothing mutates in place: ``*`` and
        # ``x`` add and drop whole beams, and a moved beam is assigned
        # over, never edited.  The list around them stays, since the
        # round-robin index has to survive that growing and shrinking.
        self.lsrs: list[tuple[int, int, int]] = []
        if image.start is not None:
            # Even a second marker halts only after the first heading is drawn.
            d = draw(rng, 4)
            self._draws += 1
            self.start = image.start
            self.pos = (*self.start, d)
            self.lsrs.append(self.pos)
            self._second_start = image.second_start

    @property
    def halted(self) -> bool:
        return self._second_start or not self.lsrs

    # The VM's language-shaped view.  Dumping the tape once the last laser
    # dies is *not* here -- that is what ``run()`` does after the final
    # step, so the VM's adapter drives it rather than ``step()``.

    #: ``ip`` is a cell of the program's own rectangle: the first two
    #: parts are a row and a column, and the rest is a heading.  Without
    #: this a caller cannot tell the pair from a call depth or a frame
    #: stack, which look identical and mean somewhere else entirely.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...]:
        """The active laser's ``(row, col, heading)``."""
        return self.pos

    @property
    def memory(self) -> list[int]:
        """The tape's cell values, without their paint flags."""
        return [v for v, _ in flatten(self.tape)]

    @property
    def _dump_state(self) -> bool | tuple[int] | tuple[int, int]:
        """Capture completed writes and the accepted part of the next write."""
        if accepted := self._writer.accepted:
            return (self._dump_prefix, accepted)
        return (self._dump_prefix,) if self._dump_prefix else self._dumped

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        return _WORKSPACE_MODEL.capture(
            pointer=self.ptr,
            tape=tuple(flatten(self.tape)),
            jumps=self.jmp,
            beam_cursor=self.ind,
            beams=tuple(self.lsrs),
            input_cursor=self.io.progress(),
            input_reads=self._input_reads,
            random_draws=self._draws,
            second_start=self._second_start,
            dumped=self._dump_state,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return (
            self.ptr,
            self.tape,
            self.jmp,
            self.ind,
            tuple(self.lsrs),
            self.io.progress(),
            self._input_reads,
            self._draws,
            self.text,
            self._second_start,
            self._dump_state,
        )

    # The all-random-outcomes search.  Its state deliberately drops ``pos``
    # and the input cursor that ``snapshot`` carries: ``pos`` is what the VM
    # reports for a step and no transition ever reads it, so keeping it would
    # split behaviourally identical states, and input is declined below.

    def branching_snapshot(self) -> _BranchState:
        """Return the current state as a branching search's starting point.

        Before the first step the initial heading is still a draw, so
        ``None`` marks the beam unplaced and :meth:`branching_successors`
        opens it into the four headings.  After it, the beams are the ones
        the run drew.  A grid that never placed a laser, or stopped on a
        second ``o``, reports empty beams, so the emptiness test halts it.
        """
        if self._second_start or not self.lsrs:
            beams: _Beams | None = ()
        else:
            beams = None if self._fresh else tuple(self.lsrs)
        return (self.tape, self.ptr, beams, self.ind, self.jmp)

    def branching_halted(self, state: object) -> bool:
        """Report whether ``state`` has no live beam left.

        The unplaced start state is never halted; a grid with no laser
        reports empty beams, which this halts on directly.
        """
        lsrs = cast(_BranchState, state)[2]
        return lsrs is not None and not lsrs

    def _read(self, row: int, col: int) -> str:
        """Return the cell at ``(row, col)``, or ``"x"`` off the grid.

        The grid is padded to a rectangle, so a beam reads ``"x"`` -- the
        self-deleting command -- only once it leaves the text.
        """
        if 0 <= row < self.rows and 0 <= col < len(self.text[0]):
            return self.text[row][col]
        return "x"

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_BranchState, ...] | None:
        """Return the state for every draw this state could make.

        Shares the move, off-grid death and ``#`` skip with :meth:`step`.
        Fanout is two at ``*`` and four at the unplaced start.  ``,``
        returns ``None`` (each branch would need its own input cursor), so
        the caller reports undecided.
        """
        if limit < 1:
            return None
        tape, ptr, lsrs, ind, jmp = cast(_BranchState, state)
        if lsrs is None:
            if limit < 4:
                return None
            return tuple(
                (tape, ptr, ((self.start[0], self.start[1], d),), ind, jmp)
                for d in range(4)
            )

        row, col, d = lsrs[ind]
        row, col = _move(row, col, d)

        if ind in jmp:
            moved = (*lsrs[:ind], (row, col, d), *lsrs[ind + 1 :])
            return ((tape, ptr, moved, (ind + 1) % len(moved), jmp - {ind}),)

        op = self._read(row, col)
        if op == ",":
            return None

        splits = (0, 1) if op == "*" else (0,)
        if len(splits) > limit:
            return None
        return tuple(
            _strip_pos(
                _advance(
                    (tape, ptr, lsrs, ind, jmp, _NO_POS),
                    op,
                    row,
                    col,
                    d,
                    None,
                    split,
                )
            )
            for split in splits
        )

    @property
    def _state(self) -> _State:
        """The machine's fields as the value the transition works on."""
        return (
            self.tape,
            self.ptr,
            tuple(self.lsrs),
            self.ind,
            self.jmp,
            self.pos,
        )

    def _restore(self, state: _State) -> None:
        """Write a transition's result back onto the machine's fields."""
        tape, self.ptr, lsrs, self.ind, self.jmp, self.pos = state
        self.tape = tape
        self.lsrs = list(lsrs)

    def step(self) -> None:
        """Move the active laser one step, dumping the tape once halted.

        The dump is the step after the halt, so
        stepping to a standstill writes what ``run`` writes; the VM adapter
        once dumped on ``not lsrs`` where ``run`` dumped on ``halted``, so a
        program stopped by a second ``o`` printed under one and not the
        other.  ``,``'s character and ``*``'s coin are read here, only when the
        cell under the beam is that command.
        """
        if self.halted:
            if not self._dumped:
                self.dump()
                self._dumped = True
            return
        self._fresh = False
        row, col, d = self.lsrs[self.ind]
        row, col = _move(row, col, d)
        self.pos = (row, col, d)

        if self.ind in self.jmp:
            self.jmp = self.jmp - {self.ind}
            self.lsrs[self.ind] = (row, col, d)
            self.ind = (self.ind + 1) % len(self.lsrs)
            return

        op = self._read(row, col)

        byte = None
        if op == ",":
            byte = self.io.input_char()
            self._input_reads += 1
        split = 0
        if op == "*":
            split = draw(self._rng, 2)
            self._draws += 1

        self._restore(_advance(self._state, op, row, col, d, byte, split))

    def dump(self) -> None:
        r"""Print the tape, honoring the ``\xff`` byte-mode marker.

        The wiki says decimal mode prints "with line breaks" and byte mode
        "with no line breaks", so decimal puts a newline *between* values
        (never trailing) -- the spec's separator.
        """
        first_row = self.text[0] if self.text else []
        byte_mode = bool(first_row) and first_row[0] == "\u00ff"
        shown = [val for val, touched in flatten(self.tape) if touched and val >= 0]
        if byte_mode:
            for index in range(self._dump_prefix, len(shown)):
                if shown[index] > 0x10FFFF:
                    raise HaltError(
                        f"LaserFuck byte mode cannot print cell value {shown[index]}"
                    )
                char = chr(shown[index])
                self._writer.write(
                    self.io, char, first=partial(self.io.print_char, char)
                )
                self._dump_prefix = index + 1
        else:
            # A separator can fail independently of either neighboring number.
            for index in range(self._dump_prefix, 2 * len(shown) - 1):
                if index % 2:
                    self._writer.write(self.io, "\n")
                else:
                    val = shown[index // 2]
                    self._writer.write(
                        self.io, str(val), first=partial(self.io.print_num, val)
                    )
                self._dump_prefix = index + 1
        self._dump_prefix = 0


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared grid and bind invocation-owned randomness."""
    if not isinstance(source, list):
        raise TypeError("laserfuck machines require source lines")
    if options.keys() - {"rng"}:
        raise TypeError("laserfuck machines accept only the rng runtime option")
    image = _prepare_grid(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, image), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: list[str], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Run a LaserFuck program, printing the tape when it halts.

    ``rng`` supplies the initial direction (``randbelow(4)``: 0=up, 1=down,
    2=left, 3=right) and each ``*`` split; ``None`` draws for real.  Same
    signature as the other drawing interpreters.
    """
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO, rng: Randomness | None = None) -> None:
    """Run a LaserFuck program, printing the tape when it halts.

    ``rng`` supplies the initial direction (``randbelow(4)``: 0=up, 1=down,
    2=left, 3=right) and each ``*`` split; ``None`` draws for real.  Same
    signature as the other drawing interpreters.
    """
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
