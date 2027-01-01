r"""Interpreter for Combientièm.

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
    No input.  At exit the whole state prints, a line each: ``Dictionary:``,
    its entries space-separated as ``("x", Interp) = "definition"`` (or
    ``Comp``), the current definition pointer's entry in brackets
    (``[("!", Comp) = "0"]``); then ``Continuation: ""``; then ``Mode:
    Interp`` or ``Mode: Comp``.  Listed are every non-empty entry and the
    pointer's entry, by character code point, Interp before Comp; every
    entry not listed is empty.  Characters, definitions and the
    continuation are JSON strings (``"`` and ``\`` escaped, control
    characters as ``\n`` or ``\uXXXX``, the rest as they are), so each
    part is one line.

Errors:
    HaltError: ``N``, ``M`` or ``L`` with no character left to remove.

Decisions:
    * The page has no I/O, so the whole state at exit is this package's
      output, its four "pieces of state": "the dictionary", the "current
      definition pointer", marked in place on its entry (listed even when
      empty), so it needs no line or label of its own, "the continuation"
      (empty at exit) and the "mode flag", last, as ``Mode``.  An entry is
      written as the page writes a pair, ``(x, Comp)``, x quoted.
    * Whitespace is a character like any other: the page's program "consists
      of a sequence of Unicode characters".
    * A character with no definition takes its step in Interp mode, though it
      does nothing there: no character is a comment (docs/limitations.md).
      The page defines a step as removing the continuation's first
      character, Comp mode appends the same character, and ``N``/``M`` can
      give it a definition later in the run.
    * ``N``, ``M`` or ``L`` on an empty continuation raises ``HaltError``:
      the page says to "remove the first character" but not what happens
      when there is none.
"""

from __future__ import annotations

from collections.abc import Mapping
from json.encoder import encode_basestring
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
from esolangs.runtime.io import IO, _BufferedOutput, dump_text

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
_MODES = ("Interp", "Comp")
_KEYS = (", Interp) = ", ", Comp) = ")
#: A JSON string with only ``"``, ``\\`` and control characters escaped.
_quote = encode_basestring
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


def _dump(state: _State, index: _Index) -> str:
    """The dictionary, the pointer's entry bracketed, the continuation, the mode."""
    mode, ptr, dictionary, cont = state
    entries = persistent.flatten(dictionary)
    chars = tuple(index)
    shown = sorted(
        (chars[at >> 1], at) for at, e in enumerate(entries) if e or at == ptr
    )
    cells = ["Dictionary:"]
    for c, at in shown:
        definition = _quote("".join(persistent.flatten(entries[at])))
        entry = f"({_quote(c)}{_KEYS[at & 1]}{definition}"
        cells.append(f"[{entry}]" if at == ptr else entry)
    rest = _quote("".join(_frames(cont)))
    return dump_text(" ".join(cells), f"Continuation: {rest}", f"Mode: {_MODES[mode]}")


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
        """Whether the continuation is empty and the state printed."""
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
        """Execute one character, or print the whole state at exit."""
        if self.halted:
            return
        if self.state[3] is None:
            self._writer.write(self.io, _dump(self.state, self.index))
            self.printed = True
        else:
            self.state = _advance(self.state, self.index)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the character index and allocate state per invocation."""
    source = require_text_source(source, options, "combientiem")
    image = (source, _index(source))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[str, _Index], io: IO) -> CompletionReport:
    """Run the program and print its whole state at exit."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print its whole state at exit."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
