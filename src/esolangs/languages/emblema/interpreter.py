"""Interpreter for Emblema.

ChuckEsoteric08's successor-machine language (wiki rev. 202346).  Two
counters ``a`` and ``b`` start at 0, with ``a`` current, and a repetition
number ``r``.  Each line is a label, commands, and a label: the first names
the line, the second jumps there once the commands are done.  The run starts
on the first line and halts after a line whose two labels are the same.  A
label is an alphanumeric string of at least two characters.

Syntax:
    ``+``    increment the current register.
    ``!``    swap the registers: the other one becomes current.
    ``*``    zero the current register.
    ``{...}``  set ``r`` to the current register, run the block, decrement
             ``r`` after each pass and stop when it reaches zero.  Blocks do
             not nest and close on their line.
    ``r``    decrement ``r``; only inside a block.
    label  between the two line labels: jump to that line if ``a = b``.

Input/output:
    No input.  At the halt both counters print, a line each, the current
    one bracketed, then the repetition number: ``Counter a: [1]``,
    ``Counter b: 1``, ``Register r: 0``.

Errors:
    ProgramError: an empty program, a line without two labels, a label
        shorter than two characters, an undefined or repeated line label,
        any other character, a nested, unmatched or unclosed block, and
        ``r`` outside a block.
    HaltError: a block entered with the current register at 0.

Decisions:
    * ``!`` switches the current register; the values stay.  The page's
      "Swaps the registers" may instead mean the values swap with ``a``
      always current.  The two readings are the same machine with the names
      exchanged, so generated programs, which end with the answer current and
      the other at 0, answer alike under both (tests run them under each).
    * Alphanumeric runs are labels and every other non-space character is a
      command, so ``!!`` is two swaps and ``rr`` is a label; the page always
      spaces its tokens and never writes either.
    * A block entered with the current register at 0 has no defined count
      (``r`` would pass zero on the first decrement), so it is an error;
      generated programs never enter one.  Skipping the body is the other
      reading.
    * A block ends only when ``r`` "becomes zero": one that ``r`` drives
      below zero keeps running.  Ending at ``r <= 0`` is the other reading;
      generated programs never use ``r``.
    * The current register carries over from line to line.
    * Both registers start at 0 with ``a`` current, and the run starts on
      the first line; the page gives no start state.
    * A block closes on its own line, and a mid-line label taken inside one
      leaves it (the page's divide snippets jump out this way); ``r`` keeps
      the count it had, as nothing on the page resets it.  ``r`` starts at
      0, like the counters, and is 0 after a block that ends ("if it becomes
      zero then the loop ends").
    * The page names no errors; the ProgramError cases above and labels
      that name no line or repeat are this package's.
    * The page has no I/O, so the counters printed at the halt are this
      package's output, named as the page names them ("two counters, named
      a and b"), the current register bracketed, then ``r`` ("a special
      register ''r''"), the page's symbols as labels.  ``r`` is nonzero at
      the halt only after a mid-line label left a block mid-pass.
    * The page's Minsky example never halts: its doubling snippet leaves a
      copy in the other register, which the next one adds back.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.emblema.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

_TOKEN = re.compile(r"[A-Za-z0-9]+|\S")
_COMMANDS = frozenset("+!*{}r")
_HINT = "use +, !, *, {, }, r and labels of two or more letters or digits"

#: A command, or the index of the line a mid-line label jumps to.
type _Op = str | int
#: One line: its commands, its block partners (``{`` and ``}`` positions,
#: each to the other) and the index of its end label.
type _Line = tuple[tuple[_Op, ...], Mapping[int, int], int]
#: Line index, position in it, (a, b), current register (0 a, 1 b), and
#: ``r``.
type _State = tuple[int, int, tuple[int, int], int, int]


def _parse(code: str) -> tuple[_Line, ...]:
    """Return the program's lines, labels resolved to line indexes."""
    raw: list[tuple[str, list[str], str]] = []
    for text in source_lines(code):
        tokens = _TOKEN.findall(text)
        if not tokens:
            continue
        for token in tokens:
            if token[0].isalnum() and token != "r" and len(token) < 2:
                raise syntax_error(
                    f"Emblema label {token!r} is shorter than two characters", _HINT
                )
            if not token[0].isalnum() and token not in _COMMANDS:
                raise syntax_error(f"{token!r} is not an Emblema command", _HINT)
        if len(tokens) < 2 or not _is_label(tokens[0]) or not _is_label(tokens[-1]):
            raise syntax_error(
                f"an Emblema line starts and ends with a label: {text.strip()!r}",
                "write a label, the commands, then the label to jump to",
            )
        raw.append((tokens[0], tokens[1:-1], tokens[-1]))
    if not raw:
        raise syntax_error(
            "an Emblema program needs at least one line",
            "write a line such as 'hh hh', which halts at once",
        )
    index: dict[str, int] = {}
    for i, (head, _, _) in enumerate(raw):
        if head in index:
            raise syntax_error(f"Emblema line label {head!r} is repeated", _HINT)
        index[head] = i

    def resolve(label: str) -> int:
        if label not in index:
            raise syntax_error(f"Emblema label {label!r} names no line", _HINT)
        return index[label]

    lines: list[_Line] = []
    for head, body, tail in raw:
        ops: list[_Op] = []
        partners: dict[int, int] = {}
        start: int | None = None
        for pos, token in enumerate(body):
            if token == "{":
                if start is not None:
                    raise syntax_error("Emblema blocks cannot be nested", _HINT)
                start = pos
            elif token == "}":
                if start is None:
                    raise syntax_error("Emblema '}' closes no block", _HINT)
                partners[start], partners[pos] = pos, start
                start = None
            elif token == "r" and start is None:
                raise syntax_error("Emblema 'r' occurs only inside a block", _HINT)
            ops.append(resolve(token) if _is_label(token) else token)
        if start is not None:
            raise syntax_error(f"Emblema block on line {head!r} is not closed", _HINT)
        lines.append((tuple(ops), partners, resolve(tail)))
    return tuple(lines)


def _is_label(token: str) -> bool:
    return token[0].isalnum() and token != "r"


def _advance(
    state: _State, lines: tuple[_Line, ...], *, swap_values: bool = False
) -> _State:
    """Execute one command, or take the end label, and return the next state.

    ``swap_values`` runs ``!`` under the page's other reading: the values swap
    and ``a`` stays current.
    """
    line, pos, regs, cur, r = state
    ops, partners, tail = lines[line]
    if pos == len(ops):
        return (tail, 0, regs, cur, r)
    op = ops[pos]
    if isinstance(op, int):
        if regs[0] == regs[1]:
            return (op, 0, regs, cur, r)
    elif op == "+":
        regs = (regs[0] + 1, regs[1]) if cur == 0 else (regs[0], regs[1] + 1)
    elif op == "*":
        regs = (0, regs[1]) if cur == 0 else (regs[0], 0)
    elif op == "!":
        if swap_values:
            regs = (regs[1], regs[0])
        else:
            cur ^= 1
    elif op == "{":
        r = regs[cur]
        if r == 0:
            raise HaltError("an Emblema block entered with the register at 0")
    elif op == "}":
        r -= 1
        if r:
            return (line, partners[pos] + 1, regs, cur, r)
    else:
        r -= 1
    return (line, pos + 1, regs, cur, r)


_WORKSPACE_MODEL = WorkspaceModel(
    "emblema-v1",
    (
        "line",
        "position",
        "registers",
        "current",
        "repetition",
        "printed",
        "input_cursor",
    ),
)


class _Machine:
    """The line, position, both registers, the current one and ``r``."""

    def __init__(self, code: str | tuple[_Line, ...], io: IO) -> None:
        self.lines = _parse(code) if isinstance(code, str) else code
        self.state: _State = (0, 0, (0, 0), 0, 0)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether a line ending on its own label finished and printed."""
        return self.printed

    @property
    def ip(self) -> tuple[int, int]:
        """The line and the position in it."""
        return self.state[0], self.state[1]

    @property
    def memory(self) -> list[int]:
        """Both registers, ``a`` first."""
        return list(self.state[2])

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        line, pos, regs, cur, r = self.state
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            line=line,
            position=pos,
            registers=regs,
            current=cur,
            repetition=r,
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, hashable for cycle detection."""
        boundary = (*self.state, self.printed, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one command, or print both registers at the halt."""
        if self.printed:
            return
        line, pos, regs, _, _ = self.state
        ops, _, tail = self.lines[line]
        if pos == len(ops) and tail == line:
            self._writer.write(self.io, _dump(regs, self.state[3], self.state[4]))
            self.printed = True
            return
        self.state = _advance(self.state, self.lines)


def _dump(regs: tuple[int, int], cur: int, r: int) -> str:
    """Both counters, a line each, the current one bracketed, then ``r``."""
    counters = (
        f"Counter {name}: [{value}]" if k == cur else f"Counter {name}: {value}"
        for k, (name, value) in enumerate(zip("ab", regs, strict=True))
    )
    return dump_text(*counters, f"Register r: {r}")


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "emblema")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[_Line, ...], io: IO) -> CompletionReport:
    """Run the program and print both registers at the halt."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print both registers at the halt."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
