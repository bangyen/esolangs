r"""Interpreter for Jumpless Language.

Hibye1217's 2026 machine with no jump or branch: an infinite program of
numbered instructions, run from instruction 1 until ``Halt``, over cells at
every integer address and a pointer.  Only ``Copy`` and ``Argument``, which
rewrite instructions, change what runs.

Syntax:
    One instruction a line; line k is instruction k, and every instruction
    not written is ``None``.  An instruction is a name and whitespace-separated
    arguments.  A value is ``r?|*\*?[+-]?[0-9]+``: ``*`` makes the number
    absolute (else relative), each ``|`` reads the cell the value addresses,
    and ``r`` keeps the notation itself, unevaluated.

Commands:
    ``Input p``        read a character into Cell p as an absolute code point
    ``Output p``       print Cell p's value, which must be absolute
    ``Move p``         move the pointer to Cell p
    ``Set p x``        Cell p = x if x is absolute, else Cell p += x
    ``Toggle p``       flip Cell p's relativeness
    ``Copy i j l``     copy instructions j.. onto i.., l of them at once
    ``Argument i p x`` set argument p of instruction i to x (absolute), to
                       the notation x (raw), or add x to it (relative)
    ``None``, ``Halt``

Execution:
    Cell p is address p if p is absolute, else pointer + p; Instruction i
    is i if absolute, else the current number + i.  A sum keeps the
    relativeness of its first term.  Every cell starts at absolute 0.

Input/output:
    Characters in, characters out; a read at EOF raises.

Errors:
    ProgramError: an unknown instruction name.
    InputExhaustedError: ``Input`` at EOF.
    HaltError: the page's Runtime Error: an executed instruction with a
        malformed or missing argument, a raw value where a number is needed,
        an instruction number below 1, a negative or absolute ``Copy``
        length, a relative or missing ``Argument`` index, and ``Output`` of
        a relative value or of a number that is no character.

Decisions:
    * An input character is stored absolute: the page leaves it open, and
      absolute lets ``Input p`` then ``Output p`` echo.  Generated programs
      copy it onto an absolute 0 with ``Set`` first, which gives absolute
      48 or 49 under either reading.
    * A relative value used as an address adds the pointer, at every ``|``
      as for Cell p: the page states it only for one level.  Generated
      programs never move the pointer, so both readings agree.
    * A relative ``Argument`` adds to an argument written as a plain number;
      one holding ``|`` or ``r`` is a notation, and adding to it is the
      page's "addition involving raws", a Runtime Error.
    * An instruction is checked only when it runs: the page lets an
      instruction that is not executed hold invalid arguments, so ``None 1``
      fails only when it runs.  An unknown name is a parse error; a blank
      line, or an empty program, is ``None``s.
    * ``Copy``'s length must be relative: revision 208032 changed "l can be
      relative or absolute" to "l must be relative ... Otherwise, Runtime
      Error", and its Turing-machine runner, which loads an absolute ``*8``,
      was not updated.  The edit is the author's last word; generated
      programs pass a relative 1, so both readings agree.
    * Past the last instruction that is not ``None`` nothing can change, so
      the snapshot collapses those numbers into one and a run there is a
      repeated state, a proved hang.
"""

import re
from collections.abc import Callable, Mapping
from functools import lru_cache
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.jumpless_language.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import keyword_hint, syntax_error

#: Argument counts.
_ARITY = {
    "Input": 1,
    "Output": 1,
    "Move": 1,
    "Set": 2,
    "Toggle": 1,
    "Copy": 3,
    "Argument": 3,
    "None": 0,
    "Halt": 0,
}
_VALUE = re.compile(r"(r?)(\|*)(\*?)([+-]?[0-9]+)")
#: A number and whether it is absolute.
type _Number = tuple[int, bool]
type _Instruction = tuple[str, tuple[str, ...]]
_NONE: _Instruction = ("None", ())
_ZERO: _Number = (0, True)
#: The instruction number and the pointer.
type _Core = tuple[int, int]
#: What one step does: the next core, cell writes, instruction writes, output.
type _Effects = tuple[
    _Core,
    tuple[tuple[int, _Number], ...],
    tuple[tuple[int, _Instruction], ...],
    str | None,
]


def _parse(code: str) -> dict[int, _Instruction]:
    """Return the written instructions by number; the rest are ``None``."""
    program: dict[int, _Instruction] = {}
    for number, line in enumerate(code.split("\n"), 1):
        words = line.split()
        if not words:
            continue
        if words[0] not in _ARITY:
            raise syntax_error(
                f"{words[0]!r} is not a Jumpless Language instruction",
                keyword_hint(words[0], list(_ARITY), "write Set, Copy, Halt, ..."),
            )
        instruction = (words[0], tuple(words[1:]))
        if instruction != _NONE:
            program[number] = instruction
    return program


@lru_cache(maxsize=4096)
def _notation(token: str) -> tuple[bool, int, bool, int]:
    """Return raw, the ``|`` depth, absolute and the number of a value."""
    found = _VALUE.fullmatch(token)
    if found is None:
        raise HaltError(f"{token!r} is not a value")
    raw, bars, star, digits = found.groups()
    return bool(raw), len(bars), bool(star), int(digits)


def _address(value: _Number, pointer: int) -> int:
    number, absolute = value
    return number if absolute else pointer + number


def _evaluate(token: str, pointer: int, read: Callable[[int], _Number]) -> _Number:
    """Return the number a non-raw value names."""
    raw, depth, absolute, number = _notation(token)
    if raw:
        raise HaltError(f"the raw value {token!r} is used as a number")
    value: _Number = number, absolute
    for _ in range(depth):
        value = read(_address(value, pointer))
    return value


def _target(value: _Number, current: int) -> int:
    number, absolute = value
    target = number if absolute else current + number
    if target < 1:
        raise HaltError(f"instruction {target} does not exist")
    return target


def _format(value: _Number) -> str:
    number, absolute = value
    return f"*{number}" if absolute else f"{number:+d}"


def _cell(
    instruction: _Instruction, pointer: int, read: Callable[[int], _Number]
) -> int:
    """Return the address of a one-cell instruction's Cell p, checking it."""
    name, args = instruction
    if len(args) != _ARITY[name]:
        raise HaltError(f"{name} takes {_ARITY[name]} arguments, got {len(args)}")
    return _address(_evaluate(args[0], pointer, read), pointer)


def _advance(
    core: _Core,
    instruction: _Instruction,
    read: Callable[[int], _Number],
    fetch: Callable[[int], _Instruction],
    byte: int | None = None,
) -> _Effects:
    """Return what one instruction does; memory and program stay untouched.

    Pure: a read arrives as ``byte``, cells and instructions are read through
    ``read`` and ``fetch``, and writes leave as the return value.
    """
    current, pointer = core
    name, args = instruction
    if len(args) != _ARITY[name]:
        raise HaltError(f"{name} takes {_ARITY[name]} arguments, got {len(args)}")
    after: _Core = (current + 1, pointer)
    if name == "Halt":
        return core, (), (), None
    if name == "None":
        return after, (), (), None
    if name == "Copy":
        to, start = (_target(_evaluate(a, pointer, read), current) for a in args[:2])
        length, absolute = _evaluate(args[2], pointer, read)
        if absolute or length < 0:
            raise HaltError("Copy needs a relative length of at least 0")
        block = tuple(fetch(start + k) for k in range(length))
        return after, (), tuple((to + k, block[k]) for k in range(length)), None
    if name == "Argument":
        to = _target(_evaluate(args[0], pointer, read), current)
        index, absolute = _evaluate(args[1], pointer, read)
        target_name, target_args = fetch(to)
        if not absolute or not 1 <= index <= len(target_args):
            raise HaltError(f"instruction {to} has no argument {index}")
        if _notation(args[2])[0]:
            token = args[2][1:]
        else:
            value = _evaluate(args[2], pointer, read)
            token = _format(value)
            if not value[1]:
                raw, depth, base_absolute, number = _notation(target_args[index - 1])
                if raw or depth:
                    raise HaltError("a relative Argument adds to a notation")
                token = _format((number + value[0], base_absolute))
        edited = (*target_args[: index - 1], token, *target_args[index:])
        return after, (), ((to, (target_name, edited)),), None
    cell = _cell(instruction, pointer, read)
    if name == "Move":
        return (current + 1, cell), (), (), None
    if name == "Input":
        if byte is None:
            raise HaltError("Input needs a character")
        return after, ((cell, (byte, True)),), (), None
    held = read(cell)
    if name == "Output":
        code, absolute = held
        if not absolute or not 0 <= code <= 0x10FFFF or 0xD800 <= code < 0xE000:
            raise HaltError(f"Output of {_format(held)}, which is no character")
        return after, (), (), chr(code)
    if name == "Toggle":
        return after, ((cell, (held[0], not held[1])),), (), None
    value = _evaluate(args[1], pointer, read)
    if not value[1]:
        value = held[0] + value[0], held[1]
    return after, ((cell, value),), (), None


_WORKSPACE_MODEL = WorkspaceModel(
    "jumpless-language-v1",
    ("cells", "pointer", "program", "instruction", "input_cursor"),
)


class _Machine:
    """The instruction number, the pointer, the cells and the program."""

    def __init__(self, code: str | dict[int, _Instruction], io: IO) -> None:
        self.io = io
        self.program = dict(_parse(code) if isinstance(code, str) else code)
        self.memory: dict[int, _Number] = {}
        self.current = 1
        self.pointer = 0
        self._halted = False
        self._writer = _BufferedOutput()
        self._input_retry = RejectedInput()

    @property
    def halted(self) -> bool:
        return self._halted

    @property
    def ip(self) -> int:
        """The number of the next instruction."""
        return self.current

    def _read(self, address: int) -> _Number:
        return self.memory.get(address, _ZERO)

    def _fetch(self, number: int) -> _Instruction:
        return self.program.get(number, _NONE)

    def _number(self) -> int:
        """The instruction number; those past the last instruction are one."""
        return min(self.current, max(self.program, default=0) + 1)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage."""
        accepted = self._writer.accepted
        number = self._number()
        return _WORKSPACE_MODEL.capture(
            cells=frozenset(self.memory.items()),
            pointer=self.pointer,
            program=frozenset(self.program.items()),
            instruction=WorkspaceVariant("pending_output", (number, accepted))
            if accepted
            else number,
            input_cursor=self._input_retry.cursor(self.io.progress()),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the run state; numbers past the last instruction are one."""
        boundary = self._input_retry.snapshot(
            (
                self._number(),
                self.pointer,
                frozenset(self.memory.items()),
                frozenset(self.program.items()),
                self.io.progress(),
            )
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        if self._halted:
            return
        instruction = self._fetch(self.current)
        byte = None
        if instruction[0] == "Input":
            # An invalid argument is a Runtime Error before any read.
            _cell(instruction, self.pointer, self._read)
            byte = self._input_retry.read(self.io, self.io.input_char)
        core, cells, edits, out = _advance(
            (self.current, self.pointer), instruction, self._read, self._fetch, byte
        )
        if out is not None:
            self._writer.write(self.io, out)
        for address, value in cells:
            if value == _ZERO:
                self.memory.pop(address, None)
            else:
                self.memory[address] = value
        for number, edited in edits:
            if edited == _NONE:
                self.program.pop(number, None)
            else:
                self.program[number] = edited
        self._halted = instruction[0] == "Halt"
        self.current, self.pointer = core


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; each invocation owns its runtime state."""
    if not isinstance(source, str):
        raise TypeError("jumpless_language machines require text source")
    if options:
        raise TypeError("jumpless_language machines accept no runtime options")
    program = _parse(source)

    def build(io: IO) -> _Machine:
        return _Machine(program, io)

    def execute(io: IO) -> CompletionReport:
        return drive(build(io), policy=CAPABILITIES.completion)

    return RuntimePlan(build, execute)


def _execute(code: str, io: IO) -> CompletionReport:
    """Run a Jumpless Language program."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Jumpless Language program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
