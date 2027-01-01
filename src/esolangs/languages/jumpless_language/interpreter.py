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
    ``Set p x``        Cell p's number = x if x is absolute, else += x; its
                       relativeness stays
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
    * A relative value used as an address adds the pointer, at every ``|``
      as for Cell p: the page states it only for one level.  Generated
      programs read a relative value through an inner ``|`` only while the
      pointer is at 0, so both readings agree.
    * A relative ``Argument`` adds to an argument written as a plain number;
      one holding ``|`` or ``r`` is a notation, which the page bars from
      the addition ("no raws or memory accesses").
    * An instruction is checked only when it runs: the page lets an
      instruction that is not executed hold invalid arguments, so ``None 1``
      fails only when it runs.  An unknown name is a parse error; a blank
      line, or an empty program, is ``None``s.
    * Past the last instruction that is not ``None`` nothing can change, so
      the snapshot collapses those numbers into one and a run there is a
      repeated state, a proved hang.
"""

import re
from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import HALTED_REPORT, CompletionReport
from esolangs.runtime._lines import source_lines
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
#: The ``|`` depth, absolute and the number of a value that is not raw.
type _Value = tuple[int, bool, int]
type _Instruction = tuple[str, tuple[str, ...]]
_NONE: _Instruction = ("None", ())
_ZERO: _Number = (0, True)
_NEXT: _Value = (0, False, 1)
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
    for number, line in enumerate(source_lines(code), 1):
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


def _evaluate(token: str, pointer: int, memory: Mapping[int, _Number]) -> _Number:
    """Return the number a non-raw value names."""
    raw, depth, absolute, number = _notation(token)
    if raw:
        raise HaltError(f"the raw value {token!r} is used as a number")
    return _resolve((depth, absolute, number), pointer, memory)


def _resolve(value: _Value, pointer: int, memory: Mapping[int, _Number]) -> _Number:
    """Read the value's cells, the first at the address its number names."""
    depth, absolute, number = value
    while depth:
        number, absolute = memory.get(number if absolute else pointer + number, _ZERO)
        depth -= 1
    return number, absolute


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
    instruction: _Instruction, pointer: int, memory: Mapping[int, _Number]
) -> int:
    """Return the address of a one-cell instruction's Cell p, checking it."""
    name, args = instruction
    if len(args) != _ARITY[name]:
        raise HaltError(f"{name} takes {_ARITY[name]} arguments, got {len(args)}")
    number, absolute = _evaluate(args[0], pointer, memory)
    return number if absolute else pointer + number


def _advance(
    core: _Core,
    instruction: _Instruction,
    memory: Mapping[int, _Number],
    program: Mapping[int, _Instruction],
    byte: int | None = None,
) -> _Effects:
    """Return what one instruction does; memory and program stay untouched.

    Pure: a read arrives as ``byte`` and writes leave as the return value.
    A generated program takes up to 10^6 steps, mostly the first three.
    """
    current, pointer = core
    name, args = instruction
    if len(args) != _ARITY[name]:
        raise HaltError(f"{name} takes {_ARITY[name]} arguments, got {len(args)}")
    after: _Core = (current + 1, pointer)
    if name == "Set":
        cell, absolute = _evaluate(args[0], pointer, memory)
        if not absolute:
            cell += pointer
        number, absolute = _evaluate(args[1], pointer, memory)
        old, kept = memory.get(cell, _ZERO)
        return after, ((cell, (number if absolute else old + number, kept)),), (), None
    if name == "Move":
        cell, absolute = _evaluate(args[0], pointer, memory)
        return (current + 1, cell if absolute else pointer + cell), (), (), None
    if name == "Copy":
        to = _target(_evaluate(args[0], pointer, memory), current)
        start = _target(_evaluate(args[1], pointer, memory), current)
        length, absolute = _evaluate(args[2], pointer, memory)
        if absolute or length < 0:
            raise HaltError("Copy needs a relative length of at least 0")
        block = [program.get(k, _NONE) for k in range(start, start + length)]
        return after, (), tuple(enumerate(block, to)), None
    if name == "Halt":
        return core, (), (), None
    if name == "None":
        return after, (), (), None
    if name == "Argument":
        to = _target(_evaluate(args[0], pointer, memory), current)
        index, absolute = _evaluate(args[1], pointer, memory)
        target_name, target_args = program.get(to, _NONE)
        if not absolute or not 1 <= index <= len(target_args):
            raise HaltError(f"instruction {to} has no argument {index}")
        if _notation(args[2])[0]:
            token = args[2][1:]
        else:
            value = _evaluate(args[2], pointer, memory)
            token = _format(value)
            if not value[1]:
                raw, depth, base_absolute, number = _notation(target_args[index - 1])
                if raw or depth:
                    raise HaltError("a relative Argument adds to a notation")
                token = _format((number + value[0], base_absolute))
        edited = (*target_args[: index - 1], token, *target_args[index:])
        return after, (), ((to, (target_name, edited)),), None
    cell = _cell(instruction, pointer, memory)
    if name == "Input":
        if byte is None:
            raise HaltError("Input needs a character")
        return after, ((cell, (byte, True)),), (), None
    held = memory.get(cell, _ZERO)
    if name == "Output":
        code, absolute = held
        if not absolute or not 0 <= code <= 0x10FFFF or 0xD800 <= code < 0xE000:
            raise HaltError(f"Output of {_format(held)}, which is no character")
        return after, (), (), chr(code)
    return after, ((cell, (held[0], not held[1])),), (), None


def _decoded(instruction: _Instruction, name: str) -> tuple[_Value, ...] | None:
    """Return the arguments of a ``name`` that has them all and none raw, else None."""
    if instruction[0] != name or len(instruction[1]) != _ARITY[name]:
        return None
    values = []
    for token in instruction[1]:
        if _VALUE.fullmatch(token) is None or token[0] == "r":
            return None
        values.append(_notation(token)[1:])
    return tuple(values)


def _pass(
    program: Mapping[int, _Instruction], start: int, length: int
) -> tuple[list[tuple[_Value, _Value | None]], _Value] | None:
    """Return the block's Moves (None second) and Sets, and what its Copy copies.

    None unless those lead to a Copy of as many instructions onto the next one.
    """
    body: list[tuple[_Value, _Value | None]] = []
    for line in range(start, start + length):
        instruction = program.get(line, _NONE)
        if (move := _decoded(instruction, "Move")) is not None:
            body.append((move[0], None))
        elif (given := _decoded(instruction, "Set")) is not None:
            body.append((given[0], given[1]))
        else:
            copy = _decoded(instruction, "Copy")
            if copy is None or copy[0] != _NEXT or copy[2] != (0, False, length):
                return None
            return body, copy[1]
    return None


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
        self.halted = False
        self._writer = _BufferedOutput()
        self._input_retry = RejectedInput()

    @property
    def ip(self) -> int:
        """The number of the next instruction."""
        return self.current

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
        if self.halted:
            return
        instruction = self.program.get(self.current, _NONE)
        name, byte = instruction[0], None
        if name == "Input":
            # An invalid argument is a Runtime Error before any read.
            _cell(instruction, self.pointer, self.memory)
            byte = self._input_retry.read(self.io, self.io.input_char)
        core, cells, edits, out = _advance(
            (self.current, self.pointer), instruction, self.memory, self.program, byte
        )
        if out is not None:
            self._writer.write(self.io, out)
        for address, value in cells:
            if value == _ZERO:
                self.memory.pop(address, None)
            else:
                self.memory[address] = value
        for number, edited in edits:
            if edited is _NONE:
                self.program.pop(number, None)
            else:
                self.program[number] = edited
        if name == "Halt":
            self.halted = True
        self.current, self.pointer = core

    def run_passes(self) -> bool:
        """Run a Copy of a block onto the next lines, and the block while it recurs.

        A pass is the block's Moves and Sets up to its own Copy.  While that one
        copies the same block, the passes only go down the program, whose text is
        written once they end, before the Copy that differs.  False, and nothing
        run, where the instruction is no such Copy.
        """
        program, memory, pointer = self.program, self.memory, self.pointer
        copy = _decoded(program.get(self.current, _NONE), "Copy")
        if copy is None or copy[0] != _NEXT:
            return False
        start, absolute = _resolve(copy[1], pointer, memory)
        if not absolute:
            start += self.current
        length, absolute = _resolve(copy[2], pointer, memory)
        if absolute or start < 1:
            return False
        if (found := _pass(program, start, length)) is None:
            return False
        block = [program.get(at, _NONE) for at in range(start, start + length)]
        body, source = found
        first = line = self.current + 1
        while True:
            for place, given in body:
                _, absolute, cell = place
                if place[0]:
                    cell, absolute = _resolve(place, pointer, memory)
                if not absolute:
                    cell += pointer
                if given is None:
                    pointer = cell
                    continue
                _, absolute, number = given
                if given[0]:
                    number, absolute = _resolve(given, pointer, memory)
                old, kept = memory.get(cell, _ZERO)
                if not absolute:
                    number += old
                if number or not kept:
                    memory[cell] = number, kept
                else:
                    memory.pop(cell, None)
            current = line + len(body)
            at, absolute = _resolve(source, pointer, memory)
            if not absolute:
                at += current
            # The block is where the last Copy put it, and still where it was
            # unless the passes are written there.
            if at != line and (at != start or start + length > first):
                break
            line = current + 1
        lap = len(body) + 1
        program.update(enumerate(block[:lap] * ((line - first) // lap), first))
        for at, instruction in enumerate(block, line):
            if instruction is _NONE:
                program.pop(at, None)
            else:
                program[at] = instruction
        self.current, self.pointer = current, pointer
        return True


def _drive(machine: _Machine) -> CompletionReport:
    """Run to the halt, the passes of a loop at once."""
    while not machine.halted:
        if not machine.run_passes():
            machine.step()
    return HALTED_REPORT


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
        return _drive(build(io))

    return RuntimePlan(build, execute)


def _execute(code: str, io: IO) -> CompletionReport:
    """Run a Jumpless Language program."""
    return _drive(_Machine(code, io))


def run(code: str, io: IO) -> None:
    """Run a Jumpless Language program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
