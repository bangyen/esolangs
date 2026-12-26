r"""Interpreter for ``_@/"``: a source tile repeated over an infinite plane.

Syntax:
    The source is one rectangular tile.  The instruction pointer (IP) and the
    data pointer (DP) start at a tile's top-left corner, facing right.  A step
    executes the IP's cell, then moves the IP one cell forward.

Commands:
    `````: turn the IP 45 degrees clockwise.
    ``~``: turn the DP 45 degrees clockwise.
    ``^``: move the DP one cell forward.
    ``/``: swap the DP's cell with the one in front of it.
    ``\``: execute the DP's cell.
    ``,``: read a character into the DP's cell.
    ``.``: print the DP's cell.
    ``|``: turn the DP 45 degrees clockwise if its cell equals the one in front.
    ``-``: turn the IP 45 degrees clockwise with probability 1/2.
    ``'``: skip the next instruction.
    ``_``: halt.
    Anything else does nothing.

Input/output:
    Characters, newlines included.

Errors:
    ProgramError: An empty program.
    InputExhaustedError: ``,`` at EOF, which ends the cat example.

Decisions:
    * A write changes one cell of the plane, not its copy in every tile: the
      page tiles the plane with the program, and its Turing-completeness proof
      keeps unbounded data there.  Generated programs run alike either way.
    * Short rows are padded with spaces, which do nothing.
    * The empty program is refused: an empty tile cannot tile the plane,
      and the page does not say what it would run.
    * ``\`` on a ``\`` executes itself forever, so the state stays put.
    * ``'`` moves the IP one extra cell, also when ``\`` executes it.
    * The truth machine does not work as printed, and stays unrepaired: on
      ``1`` it prints ``1`` and then ``.`` forever, and on ``0`` it prints
      ``0`` and never halts, as it has no ``_``.
    * ``,`` at EOF raises InputExhaustedError: the page gives EOF no value,
      and the raise is what ends its cat example.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
from types import MappingProxyType
from typing import Any, NamedTuple, cast

from esolangs.languages.at_slash_quote.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import syntax_error

type _Cell = tuple[int, int]
#: Column, row and heading.
type _Pointer = tuple[int, int, int]
#: The cells that differ from the tile.
type _Cells = Mapping[_Cell, str]
type _Writes = tuple[tuple[_Cell, str], ...]
#: A hashable state: IP, DP, changed cells, halted, input cursor.
type _Frozen = tuple[_Pointer, _Pointer, frozenset[tuple[_Cell, str]], bool, int]

#: ``(dx, dy)`` by heading: clockwise from right, rows growing downward.
_STEP = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))


class _State(NamedTuple):
    ip: _Pointer = (0, 0, 0)
    dp: _Pointer = (0, 0, 0)
    done: bool = False


def _forward(pointer: _Pointer) -> _Pointer:
    x, y, heading = pointer
    dx, dy = _STEP[heading]
    return x + dx, y + dy, heading


def _turned(pointer: _Pointer) -> _Pointer:
    return pointer[0], pointer[1], (pointer[2] + 1) % 8


def _read(pointer: _Pointer, cells: _Cells, tile: tuple[str, ...]) -> str:
    x, y, _ = pointer
    changed = cells.get((x, y))
    return tile[y % len(tile)][x % len(tile[0])] if changed is None else changed


def _command(state: _State, cells: _Cells, tile: tuple[str, ...]) -> str:
    r"""Return the command to execute, looking through one ``\``."""
    command = _read(state.ip, cells, tile)
    return _read(state.dp, cells, tile) if command == "\\" else command


def _advance(
    state: _State,
    cells: _Cells,
    tile: tuple[str, ...],
    char: str = "",
    *,
    turn: bool = False,
) -> tuple[_State, str | None, _Writes]:
    """Return the next state, any character to print, and the cells written.

    Pure: ``char`` is what ``,`` read and ``turn`` is the draw for ``-``.
    """
    ip, dp, done = state
    if done:
        return state, None, ()
    output: str | None = None
    writes: _Writes = ()
    match _command(state, cells, tile):
        case "`":
            ip = _turned(ip)
        case "~":
            dp = _turned(dp)
        case "^":
            dp = _forward(dp)
        case "/":
            front = _forward(dp)
            writes = (
                (dp[:2], _read(front, cells, tile)),
                (front[:2], _read(dp, cells, tile)),
            )
        case "\\":
            return state, None, ()
        case ",":
            writes = ((dp[:2], char),)
        case ".":
            output = _read(dp, cells, tile)
        case "|":
            if _read(dp, cells, tile) == _read(_forward(dp), cells, tile):
                dp = _turned(dp)
        case "-":
            ip = _turned(ip) if turn else ip
        case "'":
            ip = _forward(ip)
        case "_":
            return state._replace(done=True), None, ()
    return _State(_forward(ip), dp), output, writes


def _write(cells: dict[_Cell, str], writes: _Writes, tile: tuple[str, ...]) -> None:
    """Apply ``writes``, dropping a cell that is back to its tile's character."""
    for (x, y), char in writes:
        if tile[y % len(tile)][x % len(tile[0])] == char:
            cells.pop((x, y), None)
        else:
            cells[x, y] = char


_WORKSPACE_MODEL = WorkspaceModel(
    "at-slash-quote-v1", ("ip", "dp", "cells", "stopped", "input_cursor")
)


def _prepare_tile(code: Sequence[str]) -> tuple[str, ...]:
    width = max(map(len, code), default=0)
    if not width:
        raise syntax_error(
            '_@/" program cannot be empty', "provide a nonempty tile; _ halts"
        )
    return tuple(row.ljust(width) for row in code)


class _Machine:
    """The two pointers, and the cells that differ from the tile."""

    ip_shape = "grid"

    def __init__(
        self, tile: tuple[str, ...], io: IO, rng: Randomness | None = None
    ) -> None:
        self.tile = tile
        self.io = io
        self._rng = rng
        self._writer = _BufferedOutput()
        self._core = _State()
        self._cells: dict[_Cell, str] = {}
        self._view = MappingProxyType(self._cells)

    @property
    def halted(self) -> bool:
        return self._core.done

    @property
    def ip(self) -> tuple[int, ...] | None:
        """The row and column inside the tile, and the heading."""
        if self.halted:
            return None
        x, y, heading = self._core.ip
        return y % len(self.tile), x % len(self.tile[0]), heading

    @property
    def dp(self) -> _Pointer:
        """The data pointer's column, row and heading on the plane."""
        return self._core.dp

    @property
    def cells(self) -> _Cells:
        """The cells that differ from the tile, by column and row."""
        return dict(self._cells)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        done = self._core.done
        return _WORKSPACE_MODEL.capture(
            ip=self._core.ip,
            dp=self._core.dp,
            cells=frozenset(self._cells.items()),
            stopped=WorkspaceVariant("pending_output", (done, accepted))
            if accepted
            else done,
            input_cursor=self.io.progress(),
        )

    def _freeze(self, state: _State, cells: _Cells, progress: int) -> _Frozen:
        """Return a hashable state; on an unwritten plane every tile is alike.

        Reducing the pointers to one tile there lets a program that runs off
        across the plane repeat a state.
        """
        ip, dp, done = state
        if not cells:
            height, width = len(self.tile), len(self.tile[0])
            ip = ip[0] % width, ip[1] % height, ip[2]
            dp = dp[0] % width, dp[1] % height, dp[2]
        return ip, dp, frozenset(cells.items()), done, progress

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return self._writer.snapshot(self.branching_snapshot())

    def branching_snapshot(self) -> _Frozen:
        """Return immutable state for exhaustive ``-`` branch search."""
        return self._freeze(self._core, self._cells, self.io.progress())

    def branching_halted(self, state: object) -> bool:
        """Report whether an immutable state has executed ``_``."""
        return cast(_Frozen, state)[3]

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_Frozen, ...] | None:
        """Return both outcomes of ``-``, one of the rest, or ``None`` at input."""
        ip, dp, changed, done, progress = cast(_Frozen, state)
        core, cells = _State(ip, dp, done), dict(changed)
        command = "" if done else _command(core, cells, self.tile)
        turns = (False, True) if command == "-" else (False,)
        if command == "," or len(turns) > limit:
            return None
        successors = []
        for turn in turns:
            moved, _, writes = _advance(core, cells, self.tile, turn=turn)
            after = dict(cells)
            _write(after, writes, self.tile)
            successors.append(self._freeze(moved, after, progress))
        return tuple(successors)

    def step(self) -> None:
        """Execute one instruction, reading, drawing and writing as the shell."""
        if self.halted:
            return
        command = _command(self._core, self._view, self.tile)
        char = chr(self.io.input_char()) if command == "," else ""
        turn = command == "-" and draw(self._rng, 2) == 1
        core, output, writes = _advance(
            self._core, self._view, self.tile, char, turn=turn
        )
        if output is not None:
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        _write(self._cells, writes, self.tile)
        self._core = core


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared tile and bind invocation-owned randomness."""
    if not isinstance(source, list):
        raise TypeError("at_slash_quote machines require split text source")
    if options.keys() - {"rng"}:
        raise TypeError("at_slash_quote machines accept only the rng runtime option")
    return RandomRuntimePlan.driven(
        partial(_Machine, _prepare_tile(source)), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: list[str], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Execute a tile until ``_``."""
    return drive(_Machine(_prepare_tile(code), io, rng), policy=CAPABILITIES.completion)


def run(code: list[str], io: IO, rng: Randomness | None = None) -> None:
    """Execute a tile until ``_``."""
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run, shape="strip")
