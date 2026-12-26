"""Interpreter for Combientièm.

The program is a sequence of Unicode characters, every one significant.  The
state is a mode (Interp or Comp), a dictionary from (character, mode) pairs to
strings, all initially empty, a current definition pointer, initially
(猫, Interp), and the continuation, initially the whole program.  A step
removes the continuation's first character and performs its interpretation
semantics in Interp mode or its compilation semantics in Comp mode.  The run
ends when the continuation is empty.

Syntax:
    A character whose (x, Interp) entry is non-empty prepends that string in
    Interp mode; one whose (x, Comp) entry is non-empty, in Comp mode, sets
    Interp, prepends ``R`` and then the string.  Otherwise:
    ``N`` (Interp) removes the next character x, points at (x, Interp),
    empties that entry and sets Comp; ``M`` does the same for (x, Comp).
    ``R`` (Interp) sets Comp.  ``D`` (Comp) sets Interp.  ``L`` (Comp) removes
    the next character and appends it to the current definition.  Any other
    character does nothing in Interp mode and is appended in Comp mode.

Input/output:
    No input.  At exit the current definition is printed.

Errors:
    HaltError: ``N``, ``M`` or ``L`` with no character left to remove.

Decisions:
    * The page has no I/O, so the final current definition is this package's
      output.
    * Whitespace is a character like any other: the page's program "consists
      of a sequence of Unicode characters".
    * ``N``, ``M`` or ``L`` on an empty continuation raises ``HaltError``:
      the page says to "remove the first character" but not what happens
      when there is none.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.combientiem.lifecycle import CAPABILITIES
from esolangs.runtime import persistent
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

#: A definition: its characters as a persistent tape, so an append copies a
#: chunk, not the string.
type _Def = persistent.Chunked[str]
#: The continuation: frames ``(text, offset)``, nearest first, never empty.
type _Cont = tuple[tuple[str, int], _Cont] | None
#: Mode (0 Interp, 1 Comp), pointer slot, dictionary, continuation.
type _State = tuple[int, int, persistent.Chunked[_Def], _Cont]
#: Dictionary slot of each character's Interp entry; Comp is the next slot.
type _Index = Mapping[str, int]

_INTERP, _COMP = 0, 1
_START = "猫"


def _index(source: str) -> _Index:
    """Number every character that can reach the dictionary.

    Characters only ever come from the program, so its alphabet, the initial
    pointer's 猫 and the ``R`` that compilation semantics prepend bound the
    dictionary.
    """
    chars = dict.fromkeys(_START + "R" + source)
    return {c: 2 * i for i, c in enumerate(chars)}


def _initial(source: str, index: _Index) -> _State:
    dictionary = persistent.chunked([()] * (2 * len(index)))
    cont: _Cont = ((source, 0), None) if source else None
    return (_INTERP, index[_START], dictionary, cont)


def _take(cont: _Cont, c: str) -> tuple[str, _Cont]:
    """Remove the continuation's first character."""
    if cont is None:
        raise HaltError(f"{c} with no character left to remove")
    (text, offset), rest = cont
    if offset + 1 < len(text):
        return text[offset], ((text, offset + 1), rest)
    return text[offset], rest


def _prepend(cont: _Cont, definition: _Def) -> _Cont:
    return (("".join(persistent.flatten(definition)), 0), cont)


def _advance(state: _State, index: _Index) -> _State:
    """Execute one character and return the next state."""
    mode, ptr, dictionary, cont = state
    c, cont = _take(cont, "")
    slot = index[c]
    if mode == _INTERP:
        entry = persistent.get(dictionary, slot)
        if entry:
            return (mode, ptr, dictionary, _prepend(cont, entry))
        if c in "NM":
            x, cont = _take(cont, c)
            ptr = index[x] + (c == "M")
            return (_COMP, ptr, persistent.put(dictionary, ptr, ()), cont)
        if c == "R":
            return (_COMP, ptr, dictionary, cont)
        return (mode, ptr, dictionary, cont)
    entry = persistent.get(dictionary, slot + 1)
    if entry:
        cont = _prepend((("R", 0), cont), entry)
        return (_INTERP, ptr, dictionary, cont)
    if c == "D":
        return (_INTERP, ptr, dictionary, cont)
    if c == "L":
        c, cont = _take(cont, "L")
    current = persistent.append(persistent.get(dictionary, ptr), c)
    return (mode, ptr, persistent.put(dictionary, ptr, current), cont)


def _definition(state: _State) -> str:
    return "".join(persistent.flatten(persistent.get(state[2], state[1])))


def _frames(cont: _Cont) -> tuple[str, ...]:
    out: list[str] = []
    while cont is not None:
        (text, offset), cont = cont
        out.append(text[offset:])
    return tuple(out)


_WORKSPACE_MODEL = WorkspaceModel(
    "combientiem-v1",
    ("mode", "pointer", "dictionary", "continuation", "printed", "input_cursor"),
)


class _Machine:
    """The mode, dictionary, pointer and continuation."""

    def __init__(self, code: str | tuple[str, _Index], io: IO) -> None:
        source, self.index = (code, _index(code)) if isinstance(code, str) else code
        self.state: _State = _initial(source, self.index)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether the continuation is empty and the definition printed."""
        return self.printed

    def _view(self) -> tuple[int, int, tuple[tuple[str, ...], ...], tuple[str, ...]]:
        mode, ptr, dictionary, cont = self.state
        entries = tuple(
            tuple(persistent.flatten(d)) for d in persistent.flatten(dictionary)
        )
        return mode, ptr, entries, _frames(cont)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        mode, ptr, entries, frames = self._view()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            mode=mode,
            pointer=ptr,
            dictionary=entries,
            continuation="".join(frames),
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, rendered flat so hashing never recurses."""
        boundary = (*self._view(), self.printed, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one character, or print the current definition at exit."""
        if self.halted:
            return
        if self.state[3] is None:
            self._writer.write(self.io, _definition(self.state))
            self.printed = True
        else:
            self.state = _advance(self.state, self.index)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the character index and allocate state per invocation."""
    source = require_text_source(source, options, "combientiem")
    image = (source, _index(source))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[str, _Index], io: IO) -> CompletionReport:
    """Run the program and print its final current definition."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print its final current definition."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
