"""Interpreter for Very logical esolang.

Dragoneater67's 2026 combinatory logic over the {C, G, I, L, O} basis with
bit I/O combinators.  A program is one expression.  The machine rewrites the
leftmost-outermost redex until none is left, then halts.

Syntax:
    CC syntax: uppercase combinators, juxtaposition left-associative, and
    parentheses group.  Unlambda syntax: lowercase combinators and a prefix
    backtick for application.  A program with a backtick or a lowercase
    letter is Unlambda syntax; ``?``, ``1`` and ``0`` belong to both.
    ``C x y z -> x z y``; ``G x y z w -> x w (y z)``; ``I x -> x``;
    ``L x y -> x (y y)``; ``O x y -> y (x y)``.
    ``1 x`` outputs bit 1 and continues as ``x``; ``0 x`` outputs bit 0.
    A bare ``1`` or ``0`` outputs its bit and continues as ``I``.
    ``? x y`` reads a bit and continues as ``x`` on 1, ``y`` on 0.

Input/output:
    The input is a string of ``0``/``1`` characters, ended by a newline or
    EOF.  Each output bit prints as a ``0``/``1`` character.

Errors:
    ProgramError: an empty program, unbalanced parentheses or backticks, a
    character outside the program's syntax, or the two syntaxes mixed.
    ArgumentError: an input character other than ``0``, ``1`` or a newline.

Decisions:
    * ``G``, ``L`` and ``O`` follow the linked Combinatory logic table; the
      page's derivations ``B = C(G(CC)(GI))``, ``M = LI`` and ``M = OI``
      reduce as stated under them.
    * The page's truth machine ``?(LO(LO)1)0`` prints ``0`` and halts on
      ``0`` and prints ``1`` forever on ``1``; its infinite loop ``LI(LI)``
      never halts.
    * A bare ``1`` or ``0`` prints its bit and continues as ``I`` wherever
      the reduction reaches it, an argument of a stuck head included
      (``C10`` prints ``10``): the truth machine's 0 branch reaches a bare
      ``0``, and a truth machine prints ``0`` there.
    * At EOF ``? x y`` continues as ``I``, as the page states from revision
      206092.
    * Once the head has too few arguments, its arguments are normalized left
      to right.  A stuck head stays stuck, so this is the page's leftmost
      redex order.
    * Only the special-combinator I/O is implemented; the page lets the user
      choose it over Crazy J-style I/O, and its examples use it.
    * Bits are ``0``/``1`` characters; the page gives no framing.
    * The page gives no way to pick a syntax: a backtick or a lowercase
      letter selects Unlambda syntax, and whitespace is ignored in both.
    * A newline ends the input, so bits after it are never read.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ArgumentError
from esolangs.languages.very_logical_esolang.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.combinators import Args, Term, count, parse, stack, unwind
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

#: How many arguments each rewrite takes.
ARITY = {"C": 3, "G": 4, "I": 1, "L": 2, "O": 2, "1": 1, "0": 1, "?": 2}

#: A stuck head whose arguments are being normalized: the head, the
#: arguments already normal (last first), the ones still to visit, and the
#: enclosing frame.
type _Frame = tuple[str, Args, Args, _Frame] | None
#: The focused head, its arguments, and the frames around it.
type _State = tuple[str, Args, _Frame]

_HINT = "use C G I L O ? 1 0 with parentheses, or c g i l o ? 1 0 with backticks"


def _rewrite(head: str, args: Args, bit: int | None) -> tuple[str, Args]:
    """Return the head and arguments after the head's rule; ``args`` has enough."""
    assert args is not None
    x, rest = args
    if head in "I10":
        return unwind(x, rest)
    assert rest is not None
    y, rest = rest
    if head == "L":
        return unwind(x, ((y, y), rest))
    if head == "O":
        return unwind(y, ((x, y), rest))
    if head == "?":
        return unwind("I" if bit is None else x if bit else y, rest)
    assert rest is not None
    z, rest = rest
    if head == "C":
        return unwind(x, (z, (y, rest)))
    assert rest is not None
    w, rest = rest
    return unwind(x, (w, ((y, z), rest)))


def _rebuild(head: str, done: Args) -> Term:
    """Return ``head`` applied to the normal arguments ``done`` (last first)."""
    items: list[Term] = []
    while done is not None:
        item, done = done
        items.append(item)
    term: Term = head
    for item in reversed(items):
        term = (term, item)
    return term


def _advance(state: _State, bit: int | None) -> tuple[_State | None, str | None]:
    """Return the next state, or ``None`` at a normal form, and the bit printed.

    Pure: ``bit`` is the input bit (``None`` at EOF) when the head is ``?``
    with two arguments.
    """
    head, args, frame = state
    if count(args, ARITY[head]) == ARITY[head]:
        out = head if head in "10" else None
        return (*_rewrite(head, args, bit), frame), out
    if head in "10" and args is None:
        # The truth machine's 0 branch ends on a bare 0, which must print.
        return ("I", None, frame), head
    if args is not None:
        # Stuck head: normalize its first argument next.
        first, rest = args
        return (*unwind(first, None), (head, None, rest, frame)), None
    # A normal form: hand it to the enclosing frame.
    term: Term = head
    while frame is not None:
        outer, done, todo, parent = frame
        done = (term, done)
        if todo is not None:
            nxt, todo = todo
            return (*unwind(nxt, None), (outer, done, todo, parent)), None
        term, frame = _rebuild(outer, done), parent
    return None, None


def _parse_unlambda(code: str) -> Term:
    """Return the expression in Unlambda syntax: prefix backtick application."""
    stack_: list[list[Term]] = []
    result: Term | None = None
    for char in code:
        if char.isspace():
            continue
        if char == "`":
            stack_.append([])
            continue
        upper = char.upper() if char in "cgilo" else char
        if upper not in ARITY or char in "CGILO":
            raise syntax_error(
                f"{char!r} is not a Very logical esolang combinator in Unlambda syntax",
                _HINT,
            )
        if result is not None:
            raise syntax_error(
                "an Unlambda-syntax program is one expression",
                "join the expressions with backticks",
            )
        term: Term = upper
        while stack_:
            stack_[-1].append(term)
            if len(stack_[-1]) < 2:
                break
            fun, arg = stack_.pop()
            term = (fun, arg)
        else:
            result = term
    if stack_ or result is None:
        raise syntax_error(
            "an Unlambda-syntax backtick needs two expressions",
            "give each ` a function and an argument",
        )
    return result


def _prepare_source(code: str) -> _State:
    if "`" in code or any(c in "cgilo" for c in code):
        term = _parse_unlambda(code)
    else:
        term = parse(code, "".join(ARITY), "Very logical esolang", _HINT)
    return (*unwind(term, None), None)


_WORKSPACE_MODEL = WorkspaceModel(
    "very-logical-esolang-v1",
    ("expression", "frames", "input_ended", "input_bits", "input_cursor"),
)


class _Machine:
    """The focused expression, the frames around it and the input's state."""

    #: The term tree is rebuilt as it runs; ``ip`` is the argument count.
    ip_shape = "opaque"

    def __init__(self, code: str | _State, io: IO) -> None:
        self.io = io
        self.state: _State | None = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.ended = False
        self.bits = 0
        self._rejected_input: str | None = None
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        return self.state is None

    @property
    def ip(self) -> tuple[int, ...]:
        """The number of arguments on the focused spine."""
        return (0,) if self.state is None else (count(self.state[1], 1 << 62),)

    @property
    def stack(self) -> list[object]:
        """The focused head, then its arguments, first argument first."""
        return [] if self.state is None else stack(self.state[:2])

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        cursor = self.io.progress()
        state = self.state
        expression = None if state is None else (state[0], tuple(stack(state[:2])[1:]))
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            expression=(
                expression
                if accepted is None
                else WorkspaceVariant("pending_output", (expression, accepted))
            ),
            frames=None if state is None else state[2],
            input_ended=self.ended,
            input_bits=self.bits,
            input_cursor=(
                cursor
                if self._rejected_input is None
                else WorkspaceVariant("rejected_input", (cursor, self._rejected_input))
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        state: tuple[object, ...] = (
            self.state,
            self.ended,
            self.bits,
            self.io.progress(),
        )
        if self._rejected_input is not None:
            state = (*state, self._rejected_input)
        return self._writer.snapshot(state)

    def _read(self) -> int | None:
        """Return the next input bit, or ``None`` at EOF."""
        if self.ended:
            return None
        char = self._rejected_input
        if char is None:
            try:
                char = chr(self.io.input_char())
            except EOFError:
                char = None
        if char is None or char == "\n":
            self.ended = True
            return None
        if char not in "01":
            self._rejected_input = char
            raise syntax_error(
                f"Very logical esolang input must be a binary string, got {char!r}",
                "supply 0 and 1 characters, for example 1011",
                error_type=ArgumentError,
            )
        self.bits += 1
        return int(char)

    def step(self) -> None:
        state = self.state
        if state is None:
            return
        head, args, _ = state
        bit = None
        if head == "?" and count(args, 2) == 2:
            bit = self._read()
        result, out = _advance(state, bit)
        if out is not None and isinstance(self.io, ScriptedIO):
            self._writer.write(self.io, out)
            out = None
        self.state = result
        if out is not None:
            self.io.print_str(out)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "Very logical esolang")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _State, io: IO) -> CompletionReport:
    """Return completion after the native machine halts."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Very logical esolang program on the binary string read from ``io``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
