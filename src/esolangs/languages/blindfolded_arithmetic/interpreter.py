r"""Interpreter for Blindfolded Arithmetic.

ais523's 2018 language: six unbounded integer registers ``a b c d e i`` and
a list of instructions ``v0 = v1 op v2``, run cyclically with no flow
control.  ``i`` starts as the input and the others as 0.  The first division
by zero is not executed; the run halts and prints ``i`` as it stood.

Instructions are separated by newlines or ``;``, mixed freely; horizontal
whitespace may sit around any token, and blank lines are allowed.

Syntax:
    ``+`` ``-`` ``*``: integer arithmetic.
    ``/``: division truncated toward zero; a zero divisor halts.

Input/output:
    One positive decimal integer, read before the first instruction; reading
    at EOF raises.  The output is ``i`` in decimal, with no newline.

Errors:
    ProgramError: A statement that is not ``v0 = v1 op v2`` over the six
    register names, and a program with no instruction.
    InputExhaustedError: No input integer.
    ArgumentError: An input token that is not an integer, or one that is not
    positive.

Decisions:
    * A program with no instruction is malformed: "executes the list of
      instructions cyclically" defines no step for an empty list.
    * Input and output are decimal text; the spec names the values, not
      their framing.
    * "Horizontal whitespace" is space and tab; a ``\r`` passes only as part
      of a CRLF line end, and other whitespace (vertical tab, no-break
      space) is refused.
    * Only the first input token is read (``3 4`` runs as ``3``): the page's
      program "takes one input argument".
    * The page's proof sketch gives three wrong sequences: ``a = d - a``
      where ``a = i - a`` is meant, and the "push 0"/"push 1" sequences
      swapped.  They run as written; the generator does not use them.
"""

import re
from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.exceptions import ArgumentError
from esolangs.languages.blindfolded_arithmetic.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import _argument_repr, require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer, trunc_div
from esolangs.runtime.source_hints import syntax_error

#: The register names, in the order of :attr:`_Machine.memory`.
REGISTERS = "abcdei"
_REGISTER_INDEX = {name: i for i, name in enumerate(REGISTERS)}
_LINES = re.compile(r"[^;\n]+")
_STATEMENT = re.compile(r"([a-ei])[ \t]*=[ \t]*([a-ei])[ \t]*([-+*/])[ \t]*([a-ei])")
_EMPTY = "a Blindfolded Arithmetic program needs at least one instruction"
#: Destination, operator, and the two source registers, as indices.
type _Instruction = tuple[int, str, int, int]
_STATEMENT_CACHE: dict[str, _Instruction] = {}
#: The register values, and the next instruction's index.
type _State = tuple[tuple[int, ...], int]


def _parse_statement(stripped: str) -> _Instruction:
    cached = _STATEMENT_CACHE.get(stripped)
    if cached is not None:
        return cached
    parsed = _STATEMENT.fullmatch(stripped)
    if parsed is None:
        raise syntax_error(
            f"{stripped!r} is not a Blindfolded Arithmetic instruction",
            "write v0 = v1 op v2 with registers a-e or i and op one of + - * /",
        )
    v0, v1, op, v2 = parsed.groups()
    inst = (
        _REGISTER_INDEX[v0],
        op,
        _REGISTER_INDEX[v1],
        _REGISTER_INDEX[v2],
    )
    if len(_STATEMENT_CACHE) < 1024:
        _STATEMENT_CACHE[stripped] = inst
    return inst


def _parse(code: str) -> tuple[tuple[_Instruction, ...], tuple[int, ...]]:
    """Return the instructions and each one's source offset."""
    program = []
    offsets = []
    for found in _LINES.finditer(code):
        text = found.group()
        # Keep the match's raw source offsets when removing a CRLF terminator.
        if text.endswith("\r") and code.startswith("\n", found.end()):
            text = text.removesuffix("\r")
        stripped = text.strip(" \t")
        if not stripped:
            continue
        program.append(_parse_statement(stripped))
        offsets.append(found.start() + len(text) - len(text.lstrip(" \t")))
    if not program:
        raise syntax_error(
            _EMPTY, "write at least one instruction, for example i = i / a"
        )
    return tuple(program), tuple(offsets)


def _advance(state: _State, instruction: _Instruction, count: int) -> _State | None:
    """Return the state after ``instruction``, or ``None`` when it halts."""
    registers, ind = state
    target, op, left, right = instruction
    x, y = registers[left], registers[right]
    if op == "+":
        value = x + y
    elif op == "-":
        value = x - y
    elif op == "*":
        value = x * y
    elif y == 0:
        return None
    else:
        value = trunc_div(x, y)
    changed = (*registers[:target], value, *registers[target + 1 :])
    return changed, (ind + 1) % count


_WORKSPACE_MODEL = WorkspaceModel(
    "blindfolded-arithmetic-v1", ("configuration", "stopped", "input_cursor")
)


class _Machine:
    """The six registers, the instruction cursor, and whether ``i`` is printed."""

    def __init__(
        self, code: str | tuple[tuple[_Instruction, ...], tuple[int, ...]], io: IO
    ) -> None:
        self.io = io
        self._writer = _BufferedOutput()
        self.program, self.offsets = _parse(code) if isinstance(code, str) else code
        value = io.input_num()
        if value <= 0:
            raise syntax_error(
                "Blindfolded Arithmetic input must be positive, "
                f"got {_argument_repr(value)}",
                "supply a positive decimal integer, for example 1",
                error_type=ArgumentError,
            )
        self.state: _State = ((0, 0, 0, 0, 0, value), 0)
        self.halted = False

    @property
    def memory(self) -> list[int]:
        """The registers ``a b c d e i``."""
        return list(self.state[0])

    @property
    def ip(self) -> int:
        """The source offset of the next instruction."""
        return self.offsets[self.state[1]]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            configuration=(
                WorkspaceVariant(
                    "pending_output", ((self.state[0], self.state[1]), accepted)
                )
                if accepted
                else (self.state[0], self.state[1])
            ),
            stopped=self.halted,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        boundary = (self.state, self.halted, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        if self.halted:
            return
        state = _advance(self.state, self.program[self.state[1]], len(self.program))
        if state is None:
            value = self.state[0][-1]
            self._writer.write(
                self.io, format_integer(value), first=partial(self.io.print_num, value)
            )
            self.halted = True
        else:
            self.state = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "blindfolded_arithmetic")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(
    code: str | tuple[tuple[_Instruction, ...], tuple[int, ...]], io: IO
) -> CompletionReport:
    """Run a Blindfolded Arithmetic program on the integer read from ``io``."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Blindfolded Arithmetic program on the integer read from ``io``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
