r"""Interpreter for 1-866-025-4037.

Dragoneater67's 2026 combinatory logic (wiki rev. 205496).  A program is
one term in Unlambda syntax: a backtick applies the term after it to the
one after that, and every other character is a combinator.  Application is
lazy, left to right: only the head of the main term is rewritten, and a head
with too few arguments ends the run.

Syntax:
    ``k``  K'xy = y
    ``o``  Oxy = y(xy)
    ``q``  Qxyz = y(xz)
    ``r``  Rxyz = yzx
    ``0`` / ``1``  take one argument, print the bit and return the argument.
    ``?``  takes two arguments, reads a bit and returns the first on 1, the
           second on 0.

Input/output:
    The input is a string of ``0``/``1`` characters, ended by a newline or
    EOF.  A read at the end returns neither argument, so the run halts with
    ``?`` still at the head.  Each output bit prints as a ``0``/``1``
    character.

Errors:
    ProgramError: an empty program, a backtick missing a term, a term left
        over after the program, and any character that is not a combinator,
        a backtick or whitespace.
    ArgumentError: an input character other than ``0``, ``1`` or a newline.

Decisions:
    * The page names ``k``, ``o``, ``q``, ``r`` as K', O, Q and R without
      defining them; they take Smullyan's definitions above.  The page's own
      table checks under them: ``\`kk`` reduces as I, ``\`o\`kk`` as M, and
      its truth machine runs.  The table's B ``\`\`\`rqr`` and K
      ``\`\`\`rkr`` carry one backtick too many and do not parse;
      ``\`\`rqr`` and ``\`\`rkr`` reduce as B and K.
    * Terms are copied, not shared: when O or Q duplicates a term holding
      ``0`` or ``1``, each copy prints when it reaches the head.  The page
      does not say; under call-by-need a shared copy would print once.
      Generated programs never duplicate a term that prints before it is
      selected, so they answer alike under both (a blind call-by-need
      reading agreed on every generated row, 2026-12-03).
    * A bare ``0`` or ``1`` head prints its bit before the run ends.  The
      truth machine's 0 branch is a bare ``0``: without this it would print
      nothing on input 0.
    * Bits are ``0``/``1`` characters, the page giving no framing, as Kiss.
    * Whitespace is ignored between characters.
    * Reduction is weak-head, as above: `` `k`0k `` prints nothing, where
      normal order would print 0.  The page does not say.
    * A newline ends input and any other character but ``0``/``1`` is an
      ArgumentError: ``?`` "inputs a bit".
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ArgumentError
from esolangs.languages.one_866_025_4037.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.combinators import State as _State
from esolangs.runtime.combinators import Term, count, stack, unwind
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

_COMBINATORS = "koqr01?"
_HINT = "use k, o, q, r, 0, 1, ?, backticks and whitespace"


def _parse(code: str) -> Term:
    """Return the one term ``code`` spells; each backtick takes two terms."""
    # A backtick still waiting for terms is None, then its function if it has one.
    waiting: list[Term | None] = []
    done: Term | None = None
    for char in code:
        if char.isspace():
            continue
        if done is not None:
            raise syntax_error(
                f"1-866-025-4037 has a term left over at {char!r}",
                "apply the extra terms with backticks, or remove them",
            )
        if char == "`":
            waiting.append(None)
            continue
        if char not in _COMBINATORS:
            raise syntax_error(f"{char!r} is not a 1-866-025-4037 combinator", _HINT)
        term: Term = char
        while waiting and (function := waiting[-1]) is not None:
            del waiting[-2:]
            term = (function, term)
        if waiting:
            waiting.append(term)
        else:
            done = term
    if waiting:
        raise syntax_error(
            "a 1-866-025-4037 backtick is missing a term",
            "give every backtick a function and an argument",
        )
    if done is None:
        raise syntax_error(
            "a 1-866-025-4037 program needs at least one combinator",
            "write at least one combinator, for example `kk",
        )
    return done


def _advance(state: _State, bit: int | None) -> tuple[_State | None, str | None]:
    """Return the next state, or None at a halt, and the bit it outputs.

    Pure: ``bit`` is the input bit when the head is ``?`` with two arguments,
    None at the end of input.
    """
    head, args = state
    if args is None:
        return None, head if head in "01" else None
    x, rest = args
    if head in "01":
        return unwind(x, rest), head
    if rest is None:
        return None, None
    y, rest = rest
    if head == "k":
        return unwind(y, rest), None
    if head == "o":
        return unwind(y, ((x, y), rest)), None
    if head == "?":
        if bit is None:
            return None, None
        return unwind(x if bit else y, rest), None
    if rest is None:
        return None, None
    z, rest = rest
    if head == "q":
        return unwind(y, ((x, z), rest)), None
    return unwind(y, (z, (x, rest))), None


_WORKSPACE_MODEL = WorkspaceModel(
    "one-866-025-4037-v1", ("expression", "input_ended", "input_bits", "input_cursor")
)


def _prepare_source(code: str) -> _State:
    return unwind(_parse(code), None)


class _Machine:
    """The term, and the input stream's state."""

    #: The term tree is rebuilt as it runs; ``ip`` is the argument count.
    ip_shape = "opaque"

    def __init__(self, code: str | _State, io: IO) -> None:
        self.io = io
        self.state: _State = _prepare_source(code) if isinstance(code, str) else code
        self.ended = False
        self.bits = 0
        self._rejected_input: str | None = None
        self.halted = False
        self._writer = _BufferedOutput()

    @property
    def ip(self) -> tuple[int, ...]:
        """The number of arguments on the spine."""
        return (count(self.state[1], 1 << 62),)

    @property
    def stack(self) -> list[object]:
        """The head, then its arguments, first argument first."""
        return stack(self.state)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        args = []
        rest = self.state[1]
        while rest is not None:
            term, rest = rest
            args.append(term)
        cursor = self.io.progress()
        expression = (self.state[0], tuple(args))
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            expression=(
                expression
                if accepted is None
                else WorkspaceVariant("pending_output", (expression, accepted))
            ),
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
            self.halted,
            self.io.progress(),
        )
        if self._rejected_input is not None:
            state = (*state, self._rejected_input)
        return self._writer.snapshot(state)

    def _read(self) -> int | None:
        """Return the next input bit, or None at the end of input."""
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
                f"1-866-025-4037 input must be a binary string, got {char!r}",
                "supply 0 and 1 characters, for example 1011",
                error_type=ArgumentError,
            )
        self.bits += 1
        return int(char)

    def step(self) -> None:
        if self.halted:
            return
        head, args = self.state
        bit = None
        if head == "?" and count(args, 2) == 2:
            bit = self._read()
        result, out = _advance(self.state, bit)
        if out is not None:
            if isinstance(self.io, ScriptedIO):
                self._writer.write(self.io, out)
            else:
                self.io.print_str(out)
        if result is None:
            self.halted = True
            return
        self.state = result


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "1-866-025-4037")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _State, io: IO) -> CompletionReport:
    """Return completion after the native machine halts."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a 1-866-025-4037 program on the binary string read from ``io``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
