"""Interpreter for Globe.

Syntax:
    A line whose first non-space character is ``#`` is a comment.

        ``<string> <state>``  the first line: the initial string and state
        ``S0x:yz``            in state S, x after an even count of odd symbols
                              becomes yz (``S1x``: after an odd count); ``@1``
                              after the replacement makes x odd in S (``@0``:
                              even, the default)
        ``S0:T``              in state S with an even total go to T (``S1``:
                              odd); ``+``, ``!`` and then ``?`` may follow
    A state or symbol is a cased letter then subscript digits (``₀``-``₉``).
    In a symbol rule's state, ``-`` stands for any letter and ``₋`` for any
    subscript, over the states the program names.  An omitted rule leaves the
    symbol or state unchanged.

Execution:
    A state and a string of symbols, rewritten together each step.  Each
    symbol is odd or even in the current state.  A symbol's replacement depends
    on the state, the symbol, and the parity of the odd symbols before it; the
    next state, on the parity of all odd symbols.  The run halts on reaching
    the state ``$``.

Input/output:
    ``+`` increments a counter (initially 0); ``!`` prints it as a
    character and resets it.  ``?`` reads one character c, then skips the
    next ``ord(c)`` uses of ``?`` and swaps the 0 and 1 rules for the next
    step; at EOF it does neither.

Errors:
    ProgramError: A malformed line, a circumstance given twice, ``@1`` on
        one rule of a symbol's pair but not the other, a rule for ``$``,
        or a ``?`` into a state where some symbol is odd.
    HaltError: The counter passing 255, or ``?`` reading a character
        above 255.

Decisions:
    * A circumstance given twice, including by a ``-``/``₋`` expansion,
      is an error: the page calls the sugar "equivalent to writing the
      replacement multiple times" and lists one replacement "for every
      combination of circumstances".
    * The counter passing 255 and a non-byte read abort: the page calls the
      first "undefined behaviour" and has ``?`` read "one byte".
    * The swap after ``?`` covers symbol and state rules alike: the page
      swaps "``0`` and ``1`` replacements" with no exception.
    * ``?`` reads one character and uses its code point, and ``!`` prints
      the character whose code point is the counter; the page's bytes agree
      on ASCII.
    * Blank lines are skipped like comments; the first other line is the
      header.  A rule line's surrounding spaces are dropped.
    * Each replacement is a line of its own: the page says only that "the
      rest of the program consists of replacements" and writes one a line,
      so two on one line (``S0:$ S1:$``) are rejected.
    * Generated programs read their inputs with ``?``, which "reads one byte
      from input": a ``0`` or ``1`` character each and one newline after the
      last, the page's own input rather than a template embed.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.globe.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

_SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"
_ANY_LETTER, _ANY_SUBSCRIPT = "-", "₋"
_HALT = -1

#: A state change: the next state, its ``+``/``!`` actions, and a ``?``.
type _Move = tuple[int, str, bool]
#: One state's rules: by parity, the symbols' replacements (absent: kept);
#: its odd symbols; by parity, the state change.
type _Rules = tuple[
    tuple[Mapping[int, tuple[int, ...]], Mapping[int, tuple[int, ...]]],
    frozenset[int],
    tuple[_Move, _Move],
]
#: Rules by state, the initial state and string, the symbol names.
type _Image = tuple[tuple[_Rules, ...], int, tuple[int, ...], tuple[str, ...]]
#: The state, the string, the counter, ``?`` uses to skip, and the swap.
type _State = tuple[int, tuple[int, ...], int, int, bool]

_WORKSPACE_MODEL = WorkspaceModel(
    "globe-v1", ("state", "string", "counter", "skips", "swap", "input_cursor")
)


def _error(message: str) -> ValueError:
    return syntax_error(
        message,
        "write the string and state, then rules like A0x:yz@1 or A1:B+!",
        error_type=ProgramError,
    )


def _letter(char: str) -> bool:
    return unicodedata.category(char) in ("Lu", "Ll", "Lt")


def _names(text: str) -> list[str]:
    """Split ``text`` into names: a cased letter, then subscript digits."""
    names: list[str] = []
    for char in text:
        if _letter(char):
            names.append(char)
        elif char in _SUBSCRIPTS and names:
            names[-1] += char
        else:
            raise _error(f"Globe cannot read {char!r} in {text!r}")
    return names


def _one(text: str) -> str:
    names = _names(text)
    if len(names) != 1:
        raise _error(f"Globe expects one state or symbol, not {text!r}")
    return names[0]


def _circumstance(text: str) -> tuple[str, int, str | None]:
    """Split a circumstance into its state pattern, parity and symbol."""
    end = 1
    if text[1:2] == _ANY_SUBSCRIPT:
        end = 2
    else:
        while text[end : end + 1] in tuple(_SUBSCRIPTS):
            end += 1
    pattern, parity, rest = text[:end], text[end : end + 1], text[end + 1 :]
    if parity not in ("0", "1") or not (
        pattern[:1] == _ANY_LETTER or _letter(pattern[:1] or "0")
    ):
        raise _error(f"Globe circumstance is not state, 0 or 1, symbol: {text!r}")
    wild = _ANY_LETTER in pattern or _ANY_SUBSCRIPT in pattern
    if not rest and wild:
        raise _error(f"Globe wildcards are for symbol rules only: {text!r}")
    return pattern, int(parity), _one(rest) if rest else None


def _matches(pattern: str, state: str) -> bool:
    return pattern[0] in (_ANY_LETTER, state[0]) and pattern[1:] in (
        _ANY_SUBSCRIPT,
        state[1:],
    )


def _move(result: str) -> tuple[str, str, bool]:
    """Split a state replacement into its state, its actions, and a ``?``."""
    read = result.endswith("?")
    body = result.removesuffix("?")
    destination = body.rstrip("+!")
    if destination != "$":
        destination = _one(destination)
    return destination, body[len(destination) :], read


def _parse(code: str) -> _Image:
    """Lower source to per-state rule tables over numbered names."""
    lines = [line.strip() for line in source_lines(code)]
    lines = [line for line in lines if line and not line.startswith("#")]
    header = lines[0].split(" ") if lines else []
    if len(header) != 2 or not header[0]:
        raise _error("Globe's first line is the initial string, a space, a state")
    states: dict[str, int] = {}
    symbols: dict[str, int] = {}

    def state(name: str) -> int:
        return _HALT if name == "$" else states.setdefault(name, len(states))

    def symbol(name: str) -> int:
        return symbols.setdefault(name, len(symbols))

    initial = tuple(symbol(name) for name in _names(header[0]))
    start = state(header[1] if header[1] == "$" else _one(header[1]))
    changes: list[tuple[str, int, _Move]] = []
    rewrites: list[tuple[str, int, int, tuple[int, ...], str]] = []
    for line in lines[1:]:
        circumstance, colon, result = line.partition(":")
        if not colon or not circumstance or any(c.isspace() for c in line):
            raise _error(f"Globe rule is not circumstance:replacement: {line!r}")
        pattern, parity, target = _circumstance(circumstance)
        if _ANY_LETTER not in pattern and _ANY_SUBSCRIPT not in pattern:
            state(pattern)
        if target is None:
            destination, actions, read = _move(result)
            changes.append((pattern, parity, (state(destination), actions, read)))
        else:
            mark = result[-2:] if result[-2:] in ("@0", "@1") else ""
            body = tuple(
                symbol(name) for name in _names(result[: len(result) - len(mark)])
            )
            rewrites.append((pattern, parity, symbol(target), body, mark))

    names = list(states)
    replace: list[tuple[dict[int, tuple[int, ...]], dict[int, tuple[int, ...]]]] = [
        ({}, {}) for _ in names
    ]
    marks: list[dict[int, list[str]]] = [{} for _ in names]
    moves: list[list[_Move | None]] = [[None, None] for _ in names]
    for pattern, parity, move in changes:
        here = states[pattern]
        if moves[here][parity] is not None:
            raise _error(f"Globe gives {names[here]}{parity} twice")
        moves[here][parity] = move
    for pattern, parity, rewritten, body, mark in rewrites:
        for here in (i for i, name in enumerate(names) if _matches(pattern, name)):
            if rewritten in replace[here][parity]:
                raise _error(f"Globe gives {names[here]}{parity} a symbol twice")
            replace[here][parity][rewritten] = body
            marks[here].setdefault(rewritten, []).append(mark)
    odd: list[frozenset[int]] = []
    for here, by_symbol in enumerate(marks):
        if any("@1" in given and set(given) != {"@1"} for given in by_symbol.values()):
            raise _error(
                f"Globe marks a symbol @1 in one of {names[here]}'s rules only"
            )
        odd.append(frozenset(t for t, given in by_symbol.items() if "@1" in given))
    table: list[_Rules] = []
    for here in range(len(names)):
        zero, one = (move or (here, "", False) for move in moves[here])
        for entered, _, reads in (zero, one):
            if reads and entered != _HALT and odd[entered]:
                raise _error(f"Globe ? enters {names[entered]}, where a symbol is odd")
        table.append((replace[here], odd[here], (zero, one)))
    return tuple(table), start, initial, tuple(symbols)


def _advance(state: _State, rules: tuple[_Rules, ...]) -> tuple[_State, _Move]:
    """Return the state after one step and the state change it took.

    Pure: the change's actions are left to the shell.  A step costs the
    string's length plus what it writes.
    """
    here, string, counter, skips, swap = state
    replacements, odd, moves = rules[here]
    parity = int(swap)
    written: list[int] = []
    for symbol in string:
        replacement = replacements[parity].get(symbol)
        if replacement is None:
            written.append(symbol)
        else:
            written.extend(replacement)
        if symbol in odd:
            parity ^= 1
    move = moves[parity]
    return (move[0], tuple(written), counter, skips, False), move


class _Machine:
    """The run state; one step rewrites once and performs the change's actions."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self.rules, start, initial, self.names = (
            _parse(code) if isinstance(code, str) else code
        )
        self.state: _State = (start, initial, 0, 0, False)

    @property
    def halted(self) -> bool:
        return self.state[0] == _HALT

    @property
    def ip(self) -> int:
        return self.state[0]

    @property
    def memory(self) -> list[int]:
        return list(self.state[1])

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete state, hashable for cycle detection."""
        return (*self.state, self.io.progress())

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Project the whole run state and the consumed input."""
        here, string, counter, skips, swap = self.state
        return _WORKSPACE_MODEL.capture(
            state=here,
            string=string,
            counter=counter,
            skips=skips,
            swap=swap,
            input_cursor=self.io.progress(),
        )

    def step(self) -> None:
        """Rewrite once, then count, print and read as the state change says."""
        if self.halted:
            return
        (here, string, counter, skips, swap), (_, actions, read) = _advance(
            self.state, self.rules
        )
        for action in actions:
            if action == "+":
                counter += 1
                if counter > 255:
                    raise HaltError("Globe counter passed 255 (undefined behaviour)")
            else:
                self.io.print_str(chr(counter))
                counter = 0
        if read and skips:
            skips -= 1
        elif read:
            try:
                byte = self.io.input_char()
            except EOFError:
                byte = None
            if byte is not None:
                if byte > 255:
                    raise HaltError(f"Globe read {chr(byte)!r}, which is not a byte")
                skips, swap = byte, True
        self.state = (here, string, counter, skips, swap)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once and allocate state per invocation."""
    source = require_text_source(source, options, "Globe")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Globe program until it reaches ``$``."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Globe program until it reaches ``$``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
