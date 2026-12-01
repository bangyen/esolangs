"""Interpreter for pd.NA.

Brainfuck (the page's base, Branflakes, redirects there) on a tape of
8-bit wrapping cells, each a byte or NA, with a value stack.  NA passes
through arithmetic; testing it in ``[`` or ``(`` jumps to the open try
block's catch code, or halts with an error outside one.

Commands:
    ``> <``          move the pointer
    ``: + -``        set to 0, add 1, subtract 1; ``:hh``, ``+hh``, ``-hh``
                     take two lowercase hex digits
    ``?``            set NA
    ``^ v``          push the cell; pop into the cell
    ``= _ * / %``    pop first, then second; the cell becomes second op first
    ``. , &``        buffer the cell's character; read one; clear the buffer
    ``[ ] #``        loop while nonzero; break out of the innermost loop
    ``( | )``        if nonzero, else
    ``{ | }``        try, catch; ``"..."`` is a comment

Input/output:
    ``,`` reads one character, its code point modulo 256; at EOF it stores NA.
    Output is buffered and written when the program halts or fails.

Errors:
    ProgramError: Unmatched brackets, braces or parentheses; a ``|`` outside
        an if or a try block, or a second one in it; a try block without
        ``|`` or inside another; ``#`` outside a loop; an unclosed comment.
    HaltError: Testing NA outside a try block; printing NA; popping an
        empty stack.

Decisions:
    * ``&`` empties the buffer, so output waits for the halt: a written
      character cannot be taken back.
    * Brainfuck's conventions fill the gaps: cells wrap modulo 256, the
      tape grows on both sides, and other characters are comments.
    * ``.`` on NA, the page's undefined behaviour, halts with an error.
    * ``:``, ``+`` and ``-`` take an argument only when exactly two
      lowercase hex digits follow ("Hex digits are in lowercase").
    * ``|`` belongs to the innermost open ``(`` or ``{``, as in the page's
      example ``{( ... | ... ) | ...}``; ``#`` leaving a try block closes it.
    * NA divides and multiplies to NA; only a zero divisor turns bytes
      into NA.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.pd_na.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

#: A cell: a byte, or ``None`` for NA.
type _Cell = int | None

#: One operation and its argument: a byte, a jump target, or unused.
type _Op = tuple[str, int]

#: ``(ip, ptr, tape, stack, catch)``; ``catch`` is the open try block's
#: catch address, or -1.
type _State = tuple[int, int, tuple[_Cell, ...], tuple[_Cell, ...], int]

_HEX = frozenset("0123456789abcdef")
_PLAIN = frozenset("<>?^v.,&=_*/%")

_WORKSPACE_MODEL = WorkspaceModel(
    "pd-na-v1",
    ("instruction", "pointer", "tape", "stack", "output", "input_cursor"),
)


def _error(message: str, hint: str) -> ValueError:
    return syntax_error(message, hint, error_type=ProgramError)


def _close(char: str, ops: list[list[Any]], opened: list[list[Any]]) -> None:
    """Resolve the jumps of the construct ``char`` closes."""
    kind = {"]": "[", ")": "(", "}": "{"}[char]
    if not opened or opened[-1][0] != kind:
        raise _error(f"unmatched {char}", f"close each {kind} in order")
    _, start, middle = opened.pop()
    if kind == "[":
        ops.append(["]", start])
        ops[start][1] = len(ops)
    elif middle < 0:
        if kind == "{":
            raise _error("try block without |", "write { TRY | CATCH }")
        ops[start][1] = len(ops)
    else:
        ops[start][1] = middle + 1
        ops[middle][1] = len(ops)


def _parse(code: str) -> tuple[_Op, ...]:
    """Lower source to operations with resolved jumps."""
    ops: list[list[Any]] = []
    # Open constructs: (kind, op index, index of the "|" op or -1).
    opened: list[list[Any]] = []
    breaks: list[tuple[int, int]] = []  # (op index, loop's op index)
    i = 0
    while i < len(code):
        char = code[i]
        if char == '"':
            end = code.find('"', i + 1)
            if end < 0:
                raise _error("unclosed comment", 'close it with another "')
            i = end + 1
            continue
        if char in ":+-":
            digits = code[i + 1 : i + 3]
            if len(digits) == 2 and set(digits) <= _HEX:
                value, i = int(digits, 16), i + 2
            else:
                value = 0 if char == ":" else 1
            ops.append([char, value])
        elif char in _PLAIN:
            ops.append([char, 0])
        elif char in "[({":
            if char == "{" and any(kind == "{" for kind, _, _ in opened):
                raise _error("nested try block", "try blocks do not nest")
            opened.append([char, len(ops), -1])
            ops.append([char, 0])
        elif char == "|":
            if not opened or opened[-1][0] == "[" or opened[-1][2] >= 0:
                raise _error(
                    "stray |", "use | once inside ( ) or { }, in the innermost one"
                )
            opened[-1][2] = len(ops)
            ops.append(["|" if opened[-1][0] == "(" else "}", 0])
        elif char in "])}":
            _close(char, ops, opened)
        elif char == "#":
            loops = [index for index, c in enumerate(opened) if c[0] == "["]
            if not loops:
                raise _error("# outside a loop", "break only inside [ ]")
            inner = loops[-1]
            leaves_try = any(c[0] == "{" for c in opened[inner + 1 :])
            breaks.append((len(ops), opened[inner][1]))
            ops.append(["#" if leaves_try else "b", 0])
        i += 1
    if opened:
        raise _error(f"unclosed {opened[-1][0]}", "close every [ ( and {")
    for at, loop in breaks:
        ops[at][1] = ops[loop][1]
    return tuple((op, arg) for op, arg in ops)


def _na_test(catch: int) -> int:
    """The address a test of NA continues at: the open catch code."""
    if catch < 0:
        raise HaltError(
            "comparison with NA is ambiguous",
            hint="test for NA inside { TRY | CATCH }",
        )
    return catch


def _popped(stack: tuple[_Cell, ...]) -> tuple[tuple[_Cell, ...], _Cell]:
    if not stack:
        raise HaltError("pd.NA popped an empty stack", hint="push with ^ first")
    return stack[:-1], stack[-1]


def _arithmetic(op: str, first: int, second: int) -> _Cell:
    if op == "=":
        return (second + first) % 256
    if op == "_":
        return (second - first) % 256
    if op == "*":
        return (second * first) % 256
    if not first:
        return None
    return second // first if op == "/" else second % first


def _moved(op: str, ptr: int, tape: tuple[_Cell, ...]) -> tuple[int, tuple[_Cell, ...]]:
    """Move the pointer, growing the tape by a zero cell past either end."""
    if op == ">":
        ptr += 1
        return ptr, (*tape, 0) if ptr == len(tape) else tape
    return (ptr - 1, tape) if ptr else (0, (0, *tape))


def _set(op: str, arg: int, cell: _Cell) -> _Cell:
    """The cell after ``:``, ``+``, ``-`` or ``?``; NA stays NA under +/-."""
    if op == ":":
        return arg
    if op == "?" or cell is None:
        return None
    return (cell + (arg if op == "+" else -arg)) % 256


def _stacked(
    op: str, cell: _Cell, stack: tuple[_Cell, ...]
) -> tuple[tuple[_Cell, ...], _Cell | bool]:
    """The stack after a stack command, and the cell it writes (or False)."""
    if op == "^":
        return (*stack, cell), False
    if op == "v":
        return _popped(stack)
    stack, first = _popped(stack)
    stack, second = _popped(stack)
    if first is None or second is None:
        return stack, None
    return stack, _arithmetic(op, first, second)


def _advance(state: _State, ops: tuple[_Op, ...]) -> _State:
    """Return the state after one operation; ``,``'s cell is already written.

    Pure.  Output is the shell's: ``.`` and ``&`` only step on here.
    """
    ip, ptr, tape, stack, catch = state
    op, arg = ops[ip]
    cell = tape[ptr]
    nxt = ip + 1
    written: _Cell | bool = False
    if op in "><":
        ptr, tape = _moved(op, ptr, tape)
    elif op in ":+-?":
        written = _set(op, arg, cell)
    elif op in "^v=_*/%":
        stack, written = _stacked(op, cell, stack)
    elif op in "[(":
        if cell is None:
            nxt, catch = _na_test(catch), -1
        elif not cell:
            nxt = arg
    elif op in "]|":
        nxt = arg
    elif op == "{":
        catch = arg
    elif op == "}":
        nxt, catch = arg, -1
    elif op in "#b":
        nxt = arg
        if op == "#":
            catch = -1
    if written is not False:
        tape = (*tape[:ptr], written, *tape[ptr + 1 :])
    return (nxt, ptr, tape, stack, catch)


class _Machine:
    """Mutable shell: reads, the output buffer, and the pure transition."""

    def __init__(self, code: str | tuple[_Op, ...], io: IO | None = None) -> None:
        self.io = io if io is not None else IO()
        self.ops = _parse(code) if isinstance(code, str) else code
        self.state: _State = (0, 0, (0,), (), -1)
        self.output: list[str] = []

    @property
    def halted(self) -> bool:
        return self.state[0] >= len(self.ops)

    @property
    def ip(self) -> int:
        return self.state[0]

    @property
    def memory(self) -> list[object]:
        return list(self.state[2])

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete state, hashable for cycle detection."""
        return (*self.state, tuple(self.output), self.io.progress())

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Project control, tape, stack, buffered output and consumed input."""
        ip, ptr, tape, stack, catch = self.state
        return _WORKSPACE_MODEL.capture(
            instruction=(ip, catch),
            pointer=ptr,
            tape=tape,
            stack=stack,
            output="".join(self.output),
            input_cursor=self.io.progress(),
        )

    def _flush(self) -> None:
        if self.output:
            self.io.print_str("".join(self.output))
            self.output.clear()

    def step(self) -> None:
        """Execute one operation; flush the buffer at the halt or an error."""
        if self.halted:
            return
        ip, ptr, tape, stack, catch = self.state
        op = self.ops[ip][0]
        try:
            if op == ".":
                cell = tape[ptr]
                if cell is None:
                    raise HaltError("pd.NA printed NA", hint="print only bytes")
                self.output.append(chr(cell))
            elif op == "&":
                self.output.clear()
            elif op == ",":
                try:
                    value: _Cell = self.io.input_char() % 256
                except EOFError:
                    value = None
                tape = (*tape[:ptr], value, *tape[ptr + 1 :])
                self.state = (ip, ptr, tape, stack, catch)
            self.state = _advance(self.state, self.ops)
        except BaseException:
            self._flush()
            raise
        if self.state[0] >= len(self.ops):  # halted
            self._flush()


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once and allocate state per invocation."""
    source = require_text_source(source, options, "pd.NA")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[_Op, ...], io: IO) -> CompletionReport:
    """Run a pd.NA program to its end."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a pd.NA program to its end."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
