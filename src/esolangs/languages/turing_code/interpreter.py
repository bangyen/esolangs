r"""Interpreter for Turing Code.

A Turing machine.  Each state lists rules ``read,write,move,new_state``;
in a state, the rule whose ``read`` equals the cell under the head writes,
moves (``R``, ``L`` or ``Z`` to stay) and switches state.  The run halts
when no rule matches or the machine enters a state with no definition;
then the tape is printed with its leading and trailing number-0 cells
removed.

Syntax:
    ``!!DTM``               the header, first in the file
    ``set tape [a,b,...]``  cells 0, 1, ...; ``set tape -[...]`` the cells
                            left of 0, the last item at -1
    ``set state A``         the initial state
    ``A{r,w,m,B|...}``      state A's rules, no space before ``{``
A cell is a number (decimal digits) or a string (``"..."``, where ``\``
takes the next character literally); numbers and strings never compare
equal.  Unset cells hold 0.  ``#`` comments to the end of the line,
``(* ... *)`` across lines.  A state name is ``[A-Za-z_][A-Za-z0-9_]*``.

Input/output:
    No input.  At the halt the tape prints as ``[a,b,"c"]``: numbers in
    decimal, strings quoted with ``"`` and ``\`` escaped; an all-zero tape
    prints ``[]``.

Errors:
    ProgramError: A missing, repeated or non-DTM header, a malformed
        statement, a state defined twice, two rules reading one symbol, a
        repeated ``set``, or no ``set state``.

Decisions:
    * ``-[...]`` puts its last item at -1: the page's "Binary counter
      (halting)" places ``-[3,0,0,0,0,0,2]`` so the counter carries left
      to the 3 and halts there; the first item at -1 halts it on the first
      step instead.
    * ``!!NDTM`` and ``!!RTM`` raise ValueError: no example exercises the
      queue search or the random choice.
    * Numbers are non-negative integers: every example's are; a sign or a
      fraction raises ValueError.
    * Two rules reading one symbol are refused when parsed, not when
      matched: the state is a DTM error whenever it reads that symbol.
    * The printed format is the ``set tape`` list syntax, which the page's
      initialization uses and which reads back as the same tape.
    * Whitespace may separate a block's fields and the statements but is
      required only after ``set`` and a state name that another word follows:
      ``!!DTMset stateA`` reads as ``!!DTM``, ``set state A``.  The page
      refuses whitespace only before a ``{`` and requires none.
    * A ``set`` may not repeat for one side of the tape or the state.
    * No ``set state`` is refused rather than halting at once.
    * A state's rules come in one block; a second block is refused.
    * Comments and whitespace may precede the header.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.languages.turing_code.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import line_end
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

#: A cell: a number or a string, never equal across the two.
type _Symbol = int | str
#: A rule's effect: the symbol written, the head's move, the next state.
type _Rule = tuple[_Symbol, int, str]
type _Rules = Mapping[str, Mapping[_Symbol, _Rule]]
#: The rules, the initial tape (nonzero cells) and the initial state.
type _Image = tuple[_Rules, Mapping[int, _Symbol], str]

_MOVES = {"R": 1, "L": -1, "Z": 0}
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUMBER = re.compile(r"[0-9]+")
_SPACE = re.compile(r"\s*")
_SET = re.compile(r"set\s")

_WORKSPACE_MODEL = WorkspaceModel("turing-code-v1", ("state", "head", "tape"))


def _error(message: str) -> ValueError:
    return syntax_error(
        message,
        "start with !!DTM, set tape [..] and set state A, then A{read,write,R,B}",
        error_type=ProgramError,
    )


def _strip_comments(code: str) -> str:
    """Blank out comments, keeping strings whole."""
    out: list[str] = []
    i = 0
    while i < len(code):
        if code[i] == '"':
            end = i + 1
            while end < len(code) and code[end] != '"':
                end += 2 if code[end] == "\\" else 1
            if end >= len(code):
                raise _error("Turing Code string is not closed")
            out.append(code[i : end + 1])
            i = end + 1
        elif code[i] == "#":
            end = line_end(code, i)
            i = len(code) if end < 0 else end
        elif code.startswith("(*", i):
            end = code.find("*)", i + 2)
            if end < 0:
                raise _error("Turing Code block comment is not closed")
            out.append(" ")
            i = end + 2
        else:
            out.append(code[i])
            i += 1
    return "".join(out)


class _Reader:
    """A cursor over comment-free source."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.at = 0

    def space(self) -> None:
        self.at = _SPACE.match(self.text, self.at).end()  # type: ignore[union-attr]

    def done(self) -> bool:
        self.space()
        return self.at >= len(self.text)

    def take(self, literal: str) -> bool:
        if self.text.startswith(literal, self.at):
            self.at += len(literal)
            return True
        return False

    def expect(self, literal: str) -> None:
        if not self.take(literal):
            raise _error(f"Turing Code expects {literal!r} at {self.rest()!r}")

    def name(self) -> str:
        match = _NAME.match(self.text, self.at)
        if match is None:
            raise _error(f"Turing Code expects a state name at {self.rest()!r}")
        self.at = match.end()
        return match.group()

    def symbol(self) -> _Symbol:
        self.space()
        if self.take('"'):
            chars: list[str] = []
            while not self.take('"'):
                if self.take("\\"):
                    pass
                chars.append(self.text[self.at])
                self.at += 1
            return "".join(chars)
        match = _NUMBER.match(self.text, self.at)
        if match is None:
            raise _error(f"Turing Code expects a number or string at {self.rest()!r}")
        self.at = match.end()
        if self.text[self.at : self.at + 1] in (".", "e", "E"):
            raise _error("Turing Code numbers here are non-negative integers")
        return int(match.group())

    def rest(self) -> str:
        return self.text[self.at : self.at + 20]


def _items(reader: _Reader) -> list[_Symbol]:
    """Read a bracketed, comma-separated list of cells."""
    reader.space()
    reader.expect("[")
    items: list[_Symbol] = []
    reader.space()
    if not reader.take("]"):
        items.append(reader.symbol())
        reader.space()
        while reader.take(","):
            items.append(reader.symbol())
            reader.space()
        reader.expect("]")
    return items


def _block(reader: _Reader, name: str) -> dict[_Symbol, _Rule]:
    """Read a state's rules after its ``{``, through the ``}``."""
    table: dict[_Symbol, _Rule] = {}
    reader.space()
    if reader.take("}"):
        return table
    while True:
        read = reader.symbol()
        reader.space()
        reader.expect(",")
        write = reader.symbol()
        reader.space()
        reader.expect(",")
        reader.space()
        move = reader.text[reader.at : reader.at + 1]
        if move not in _MOVES:
            raise _error(f"Turing Code moves R, L or Z, not {reader.rest()!r}")
        reader.at += 1
        reader.space()
        reader.expect(",")
        reader.space()
        target = reader.name()
        if read in table:
            raise _error(f"Turing Code DTM state {name!r} reads {read!r} twice")
        table[read] = (write, _MOVES[move], target)
        reader.space()
        if reader.take("}"):
            return table
        reader.expect("|")


def _parse(code: str) -> _Image:
    """Lower source to rule tables, the initial tape and the initial state."""
    reader = _Reader(_strip_comments(code))
    reader.space()
    if reader.take("!!NDTM") or reader.take("!!RTM"):
        raise _error("Turing Code runs !!DTM only: no example exercises the others")
    if not reader.take("!!DTM"):
        raise _error("Turing Code needs the !!DTM header first")
    rules: dict[str, dict[_Symbol, _Rule]] = {}
    tape: dict[int, _Symbol] = {}
    sides: set[str] = set()
    start: str | None = None
    while not reader.done():
        if reader.take("!!"):
            raise _error("Turing Code allows one file header")
        if _SET.match(reader.text, reader.at):
            reader.at += 3
            reader.space()
            if reader.take("state"):
                reader.space()
                if start is not None:
                    raise _error("Turing Code sets the state twice")
                start = reader.name()
                continue
            reader.expect("tape")
            reader.space()
            side = "-" if reader.take("-") else "+"
            if side in sides:
                raise _error("Turing Code sets the same side of the tape twice")
            sides.add(side)
            items = _items(reader)
            first = 0 if side == "+" else -len(items)
            for offset, item in enumerate(items):
                if not _is_blank(item):
                    tape[first + offset] = item
            continue
        name = reader.name()
        if not reader.take("{"):
            raise _error(f"Turing Code expects '{{' right after {name!r}")
        if name in rules:
            raise _error(f"Turing Code defines {name!r} twice")
        rules[name] = _block(reader, name)
    if start is None:
        raise _error("Turing Code needs set state")
    return rules, tape, start


def _advance(state: str, symbol: _Symbol, rules: _Rules) -> _Rule | None:
    """Return the rule ``state`` applies to ``symbol``, or None at a halt."""
    table = rules.get(state)
    return None if table is None else table.get(symbol)


def _render(symbol: _Symbol) -> str:
    if isinstance(symbol, int):
        return str(symbol)
    return '"' + symbol.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _is_blank(symbol: _Symbol) -> bool:
    return isinstance(symbol, int) and symbol == 0


class _Machine:
    """The tape (nonzero cells), the head and the state."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self.rules, tape, self.state = _parse(code) if isinstance(code, str) else code
        self.tape: dict[int, _Symbol] = dict(tape)
        self.head = 0
        self.printed = False

    def _rule(self) -> _Rule | None:
        return _advance(self.state, self.tape.get(self.head, 0), self.rules)

    @property
    def halted(self) -> bool:
        return self.printed

    @property
    def ip(self) -> int:
        return self.head

    @property
    def memory(self) -> list[_Symbol]:
        cells = sorted(self.tape)
        if not cells:
            return []
        return [self.tape.get(i, 0) for i in range(cells[0], cells[-1] + 1)]

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete state, hashable for cycle detection."""
        return (self.state, self.head, frozenset(self.tape.items()), self.printed)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Project the state, the head and the nonzero cells."""
        return _WORKSPACE_MODEL.capture(
            state=self.state, head=self.head, tape=frozenset(self.tape.items())
        )

    def step(self) -> None:
        """Apply one rule, or print the tape when none applies."""
        if self.printed:
            return
        rule = self._rule()
        if rule is None:
            self.io.print_str("[" + ",".join(map(_render, self.memory)) + "]")
            self.printed = True
            return
        write, move, self.state = rule
        if _is_blank(write):
            self.tape.pop(self.head, None)
        else:
            self.tape[self.head] = write
        self.head += move


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once and allocate state per invocation."""
    source = require_text_source(source, options, "Turing Code")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Turing Code program until it halts and prints its tape."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Turing Code program until it halts and prints its tape."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
