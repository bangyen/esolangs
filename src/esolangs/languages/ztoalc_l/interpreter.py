"""Interpreter for ZTOALC L.

Syntax:
    Line 1 holds a positive integer, the starting instruction pointer (IP);
    every later line is blank or one instruction, its words separated by
    whitespace.  An expression is one word: ``input``, a number (``-29``), a
    variable name, ``[size]`` (a new array of ``size`` cells), or any of these
    followed by ``[index]`` subscripts.

Commands:
    ``print expr``     print the character with code expr (0 to 127)
    ``jump if expr``   a nonzero expr moves IP to IP + 1 instead of the step
    ``lhs = rhs``      store rhs; a new name defines a variable
    ``lhs += rhs``     add rhs to the number at lhs
    ``lhs -= rhs``     subtract rhs from the number at lhs

Execution:
    Until IP is 1: run line IP if it exists, then halve IP if it is even,
    else set it to 3 IP + 1 (the Collatz step), unless a jump was taken.

Input/output:
    ``input`` reads one character and is its code; a line reads every
    ``input`` it names, once each, in text order, before it runs.

Errors:
    ProgramError: line 1 is not a positive integer, or an instruction is
        malformed (unknown command, missing word, bad subscript, an lhs that
        is not a name with subscripts).
    InputExhaustedError: a line names ``input`` at EOF.
    HaltError: an undefined variable, a subscript out of range or into a
        number, an array where a number is needed, a negative array size, or
        ``print`` outside 0..127.

Decisions:
    * The page never says what a new array holds; its cells read 0.  The
      generator writes every cell it reads.
    * "put the value of rhs into lhs": an array is stored by reference, so
      ``b = a`` then ``b[0] = 1`` changes ``a[0]``, as this repo's
      interpreter of 2026-09 did; the pinned page links none.
    * Subscripts count from 0; an index outside 0..size-1 halts.
    * ``lhs += rhs`` evaluates lhs's subscripts once, so ``a[input] += 1``
      reads one character.
    * ``jump`` must be followed by the word ``if``, as every use on the page
      is; ``print`` outside the page's 0..127 halts rather than printing.
    * A line reads its ``input`` words in text order, all before it runs,
      lhs before rhs; the page gives no evaluation order.
    * ``input`` at EOF raises: the page gives EOF no value.
    * Words split on any whitespace; the page's examples use single spaces
      and state no rule.
    * Every line is parsed at load, so a malformed line is refused even if
      the pointer never reaches it; the page does not say when lines parse.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.ztoalc_l.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import check_address, require_text_source
from esolangs.runtime.io import IO

#: A run-time value: an integer, or a live array (shared by reference).
type Value = int | list[Value]

#: What an unwritten array cell reads: the page leaves it unstated.
_NEW_CELL = 0

_WORKSPACE_MODEL = WorkspaceModel(
    "ztoalc-l-v1", ("variables", "instruction", "input_cursor")
)

#: A parsed expression: ``("in",)``, ``("num", n)``, ``("var", name)``,
#: ``("new", size)`` or ``("idx", base, index)``.
type Expr = tuple[Any, ...]

#: A parsed line: ``None`` (blank), ``("print", e)``, ``("jump", e)`` or
#: ``(op, name, subscripts, rhs)`` with op one of ``=``, ``+=``, ``-=``.
type Line = tuple[Any, ...] | None

#: What a step asks the shell to do: ``("print", code)`` or
#: ``("store", name, indexes, value)``.
type Effect = tuple[Any, ...]


def _parse_expr(word: str, pos: int, lineno: int) -> tuple[Expr, int]:
    """Parse one expression of ``word`` from ``pos``; return it and the end."""
    if pos >= len(word):
        raise ValueError(f"line {lineno}: {word!r} ends where an expression was due")
    if word[pos] == "[":
        size, pos = _parse_expr(word, pos + 1, lineno)
        expr: Expr = ("new", size)
        pos = _close(word, pos, lineno)
    else:
        end = pos
        while end < len(word) and word[end] not in "[]":
            end += 1
        tok = word[pos:end]
        if not tok:
            raise ValueError(f"line {lineno}: {word!r} has an empty expression")
        if tok == "input":
            expr = ("in",)
        elif tok.lstrip("-").isdigit() and tok != "-":
            expr = ("num", int(tok))
        else:
            expr = ("var", tok)
        pos = end
    while pos < len(word) and word[pos] == "[":
        index, pos = _parse_expr(word, pos + 1, lineno)
        pos = _close(word, pos, lineno)
        expr = ("idx", expr, index)
    return expr, pos


def _close(word: str, pos: int, lineno: int) -> int:
    if pos >= len(word) or word[pos] != "]":
        raise ValueError(f"line {lineno}: {word!r} is missing a ']'")
    return pos + 1


def _expr(word: str, lineno: int) -> Expr:
    expr, pos = _parse_expr(word, 0, lineno)
    if pos != len(word):
        raise ValueError(f"line {lineno}: {word!r} has text after its expression")
    return expr


def _parse_line(text: str, lineno: int) -> Line:
    words = text.split()
    if not words:
        return None
    if words[0] == "print" and len(words) == 2:
        return ("print", _expr(words[1], lineno))
    if words[0] == "jump" and len(words) == 3 and words[1] == "if":
        return ("jump", _expr(words[2], lineno))
    if len(words) == 3 and words[1] in ("=", "+=", "-="):
        lhs = _expr(words[0], lineno)
        subs: list[Expr] = []
        while lhs[0] == "idx":
            subs.append(lhs[2])
            lhs = lhs[1]
        if lhs[0] != "var":
            raise ValueError(f"line {lineno}: {words[0]!r} is not a name to store into")
        return (words[1], lhs[1], tuple(reversed(subs)), _expr(words[2], lineno))
    raise ValueError(f"line {lineno}: {text.strip()!r} is not an instruction")


def _reads(node: Any) -> int:
    """How many ``input`` atoms a parsed line or expression names."""
    if node == ("in",):
        return 1
    if isinstance(node, tuple):
        return sum(_reads(part) for part in node)
    return 0


def _prepare_source(code: str) -> tuple[int, tuple[Line, ...], tuple[int, ...]]:
    """Parse ``code``: the start pointer, the lines from 2 on, and their reads."""
    lines = code.split("\n")
    head = lines[0].strip()
    if not head.isdigit() or int(head) < 1:
        raise ValueError(f"line 1 must be a positive integer pointer, got {head!r}")
    parsed = tuple(_parse_line(text, k) for k, text in enumerate(lines[1:], 2))
    return int(head), parsed, tuple(_reads(line) for line in parsed)


def _number(value: Value, what: str) -> int:
    if not isinstance(value, int):
        raise HaltError(f"{what} needs a number, but the value is an array")
    return value


def _cell(array: Value, index: int) -> Value:
    if not isinstance(array, list):
        raise HaltError(f"subscript [{index}] into the number {array}")
    if not 0 <= index < len(array):
        raise HaltError(f"subscript {index} is out of range for {len(array)} cells")
    return array[index]


def _eval(expr: Expr, var: Mapping[str, Value], reads: list[int]) -> Value:
    """Evaluate ``expr``, taking ``input`` values from the front of ``reads``."""
    kind = expr[0]
    if kind == "num":
        return expr[1]  # type: ignore[no-any-return]
    if kind == "in":
        return reads.pop(0)
    if kind == "var":
        if expr[1] not in var:
            raise HaltError(f"{expr[1]!r} is not defined")
        return var[expr[1]]
    if kind == "new":
        size = _number(_eval(expr[1], var, reads), "an array size")
        if size < 0:
            raise HaltError(f"an array cannot have {size} cells")
        check_address(size, "ZTOALC L")
        return [_NEW_CELL] * size
    base = _eval(expr[1], var, reads)
    return _cell(base, _number(_eval(expr[2], var, reads), "a subscript"))


def _stored(expr: Expr, var: Mapping[str, Value], reads: list[int]) -> object:
    """Evaluate an assigned ``expr``: a number, or how to find its array.

    An array is ``("new", size)`` or ``("ref", name, indexes)``, so the
    transition hands back no live list; the shell builds or finds it.
    """
    kind = expr[0]
    if kind == "new":
        size = _number(_eval(expr[1], var, reads), "an array size")
        if size < 0:
            raise HaltError(f"an array cannot have {size} cells")
        check_address(size, "ZTOALC L")
        return ("new", size)
    chain: list[Expr] = []
    base = expr
    while base[0] == "idx":
        chain.append(base[2])
        base = base[1]
    if base[0] != "var":
        # A number, input, or a cell of a new array: always a number.
        return _number(_eval(expr, var, reads), "a stored value")
    value: Value = _eval(base, var, reads)
    path: list[int] = []
    for index_expr in reversed(chain):
        index = _number(_eval(index_expr, var, reads), "a subscript")
        value = _cell(value, index)
        path.append(index)
    return ("ref", base[1], tuple(path)) if isinstance(value, list) else value


def _advance_line(
    ip: int, line: Line, var: Mapping[str, Value], inputs: tuple[int, ...]
) -> tuple[int, tuple[Effect, ...]]:
    """Return the next pointer and what the line at ``ip`` asks done.

    Pure: ``inputs`` are the codes the shell read for the line's ``input``
    atoms, and a store is returned, not made, so it reaches the live arrays.
    """
    step = ip // 2 if ip % 2 == 0 else 3 * ip + 1
    if line is None:
        return step, ()
    reads = list(inputs)
    if line[0] == "print":
        code = _number(_eval(line[1], var, reads), "print")
        if not 0 <= code <= 127:
            raise HaltError(f"print {code} is outside 0..127")
        return step, (("print", code),)
    if line[0] == "jump":
        taken = _number(_eval(line[1], var, reads), "jump") != 0
        return (ip + 1 if taken else step), ()
    op, name, subs, rhs = line
    indexes = tuple(_number(_eval(s, var, reads), "a subscript") for s in subs)
    value: object
    if op == "=":
        value = _stored(rhs, var, reads)
    else:
        if name not in var:
            raise HaltError(f"{name!r} is not defined")
        current: Value = var[name]
        for index in indexes:
            current = _cell(current, index)
        delta = _number(_eval(rhs, var, reads), op)
        value = _number(current, op) + (delta if op == "+=" else -delta)
    if indexes:
        if name not in var:
            raise HaltError(f"{name!r} is not defined")
        target = var[name]
        for index in indexes[:-1]:
            target = _cell(target, index)
        _cell(target, indexes[-1])  # range and type check before the shell writes
    return step, (("store", name, indexes, value),)


def _canonical(value: Value, ids: dict[int, int]) -> object:
    """A hashable form of ``value`` that keeps which arrays are shared."""
    if isinstance(value, int):
        return value
    if id(value) in ids:
        return ("ref", ids[id(value)])
    ids[id(value)] = len(ids)
    return ("arr", ids[id(value)], tuple(_canonical(v, ids) for v in value))


class _Machine:
    """Per-run ZTOALC L state: the pointer and the variables."""

    def __init__(
        self, image: tuple[int, tuple[Line, ...], tuple[int, ...]], io: IO
    ) -> None:
        self.io = io
        self._ip, self._lines, self._counts = image
        self.variables: dict[str, Value] = {}
        self._line_inputs: list[int] = []
        self._rejected_input = RejectedInput()

    @property
    def ip(self) -> int:
        """The current instruction pointer (a line number)."""
        return self._ip

    @property
    def halted(self) -> bool:
        """Whether the pointer has reached 1."""
        return self._ip == 1

    def _frozen(self) -> tuple[tuple[str, object], ...]:
        ids: dict[int, int] = {}
        return tuple(
            (name, _canonical(self.variables[name], ids))
            for name in sorted(self.variables)
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and storage."""
        ip: int | WorkspaceVariant = self._ip
        fault = self._rejected_input.details
        if self._line_inputs or fault is not None:
            ip = WorkspaceVariant(
                "pending_input", (ip, tuple(self._line_inputs), fault)
            )
        return _WORKSPACE_MODEL.capture(
            variables=self._frozen(), instruction=ip, input_cursor=self.io.progress()
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        state = (self._ip, self._frozen(), self.io.progress())
        fault = self._rejected_input.details
        if self._line_inputs or fault is not None:
            return (*state, tuple(self._line_inputs), fault)
        return state

    def _value(self, stored: object) -> Value:
        """Build or find the value a store names."""
        if isinstance(stored, int):
            return stored
        assert isinstance(stored, tuple)
        if stored[0] == "new":
            return [_NEW_CELL] * stored[1]
        value = self.variables[stored[1]]
        for index in stored[2]:
            value = value[index]  # type: ignore[index]
        return value

    def step(self) -> None:
        """Execute the line at the pointer, then move the pointer."""
        if self.halted:
            return
        k = self._ip - 2
        line = self._lines[k] if 0 <= k < len(self._lines) else None
        count = self._counts[k] if 0 <= k < len(self._lines) else 0
        while len(self._line_inputs) < count:
            self._line_inputs.append(
                self._rejected_input.read(self.io, self.io.input_char)
            )
        self._ip, effects = _advance_line(
            self._ip, line, self.variables, tuple(self._line_inputs)
        )
        self._line_inputs.clear()
        for effect in effects:
            if effect[0] == "print":
                self.io.print_char(chr(effect[1]))
            else:
                _, name, indexes, stored = effect
                value = self._value(stored)
                if not indexes:
                    self.variables[name] = value
                    continue
                target = self.variables[name]
                for index in indexes[:-1]:
                    target = target[index]  # type: ignore[index]
                target[indexes[-1]] = value  # type: ignore[index]


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "ztoalc_l")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(
    code: str | tuple[int, tuple[Line, ...], tuple[int, ...]], io: IO
) -> CompletionReport:
    """Run a ZTOALC L program."""
    image = _prepare_source(code) if isinstance(code, str) else code
    return drive(_Machine(image, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a ZTOALC L program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
