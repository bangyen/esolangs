"""Interpreter for Backstroke.

A program is a sequence of instructions ``[a b (c) d ...]``: a permutation
array with one element in parentheses.  The parenthesized element's index
is the instruction's own initial position in its neighborhood, its
position the instruction's final position.  Infinite nops ``[(0)]`` pad
both ends.  A step applies the current instruction's permutation (entry j
of the new neighborhood is the old entry at the j-th index), follows the
instruction if it moved, then moves one instruction right.  Execution
starts at the first instruction written and halts when the current
instruction and every one after it are nops.

Input/output:
    No input.  At exit one line prints the instruction list,
    ``Instructions: [1 (0)] [[(0) 1]]``: space-separated, from the first to
    the last that is not ``[(0)]``, widened to the pointer's instruction,
    which is bracketed.

Errors:
    ProgramError: text that is not a sequence of permutation instructions
        with one parenthesized element.

Decisions:
    * The page has no I/O, so the final state is this package's output: the
      instruction list (the page's "sequence of instructions") and the
      instruction pointer, marked in place.  The nops beyond are not
      printed, but the one under the pointer is, as ``[[(0)]]``.
    * A nop is any identity permutation: the page's nops "do nothing", and
      every instruction that does nothing leaves the same state.
    * Elements are whitespace-separated decimal tokens, and the marked one
      is written ``(n)`` with no space inside: ``[1 ( 0 )]`` and ``[1(0)]``
      are refused.  Whitespace between instructions is ignored.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.languages.backstroke.lifecycle import CAPABILITIES
from esolangs.runtime import persistent
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text

#: The tape of instruction ids, the absolute position of its first cell, the
#: instruction pointer, the count of non-nops right of it, and halted.
type _State = tuple[persistent.Chunked[int], int, int, int, bool]

_INSTRUCTION = re.compile(r"\[([^\[\]]*)\]")


class _Image:
    """Distinct instructions by id (0 is ``[(0)]``) and the program's ids."""

    def __init__(self, source: str) -> None:
        self.texts = ["[(0)]"]
        self.perms: list[tuple[tuple[int, ...], int]] = [((0,), 0)]
        ids: dict[str, int] = {"[(0)]": 0}
        program: list[int] = []
        at = 0
        for match in _INSTRUCTION.finditer(source):
            if source[at : match.start()].strip():
                raise ProgramError(
                    f"text between instructions: {source[at : match.start()]!r}"
                )
            at = match.end()
            text = self._canonical(match.group(1))
            if text not in ids:
                ids[text] = len(self.texts)
                self.texts.append(text)
                self.perms.append(self._parse(match.group(1)))
            program.append(ids[text])
        if source[at:].strip():
            raise ProgramError(f"text after the last instruction: {source[at:]!r}")
        self.program = tuple(program)
        self.nop = tuple(arr == tuple(range(len(arr))) for arr, _ in self.perms)

    @staticmethod
    def _parse(body: str) -> tuple[tuple[int, ...], int]:
        tokens = body.split()
        marked = [k for k, t in enumerate(tokens) if re.fullmatch(r"\(\d+\)", t)]
        if len(marked) != 1 or not all(re.fullmatch(r"\d+|\(\d+\)", t) for t in tokens):
            raise ProgramError(f"[{body}] needs one parenthesized element")
        arr = tuple(int(t.strip("()")) for t in tokens)
        if sorted(arr) != list(range(len(arr))):
            raise ProgramError(f"[{body}] is not a permutation array")
        return arr, marked[0]

    @staticmethod
    def _canonical(body: str) -> str:
        return "[" + " ".join(body.split()) + "]"


def _initial(image: _Image) -> _State:
    program = image.program
    ahead = sum(not image.nop[i] for i in program[1:])
    return (persistent.chunked(program or (0,)), 0, 0, ahead, False)


def _cover(
    tape: persistent.Chunked[int], lo: int, start: int, stop: int
) -> tuple[persistent.Chunked[int], int]:
    """Pad ``tape`` with nops so it covers ``[start, stop)``."""
    while start < lo:
        tape, lo = persistent.prepend(tape, 0), lo - 1
    while lo + persistent.length(tape) < stop:
        tape = persistent.append(tape, 0)
    return tape, lo


def _advance(state: _State, image: _Image) -> _State:
    """Apply the current instruction, follow it, then move right."""
    tape, lo, ip, ahead, halted = state
    current = persistent.get(tape, ip - lo)
    nop = image.nop
    if nop[current] and not ahead:
        return (tape, lo, ip, ahead, True)
    arr, pos = image.perms[current]
    if not nop[current]:
        base = ip - arr[pos]
        tape, lo = _cover(tape, lo, base, base + len(arr))
        old = [persistent.get(tape, base + j - lo) for j in range(len(arr))]
        new_ip = base + pos
        ahead -= sum(not nop[old[j]] for j in range(len(arr)) if base + j > ip)
        for j, k in enumerate(arr):
            tape = persistent.put(tape, base + j - lo, old[k])
        ahead += sum(not nop[old[k]] for j, k in enumerate(arr) if base + j > new_ip)
        ip = new_ip
    ip += 1
    tape, lo = _cover(tape, lo, ip, ip + 1)
    ahead -= not nop[persistent.get(tape, ip - lo)]
    return (tape, lo, ip, ahead, halted)


def _dump(state: _State, image: _Image) -> str:
    """``Instructions:`` and the list, the pointer's instruction bracketed."""
    tape, lo, ip, _, _ = state
    cells = persistent.flatten(tape)
    at = ip - lo
    used = [k for k, c in enumerate(cells) if c]
    first, last = min([*used[:1], at]), max([*used[-1:], at])
    texts = [image.texts[c] for c in cells[first : last + 1]]
    texts[at - first] = f"[{texts[at - first]}]"
    return dump_text("Instructions: " + " ".join(texts))


_WORKSPACE_MODEL = WorkspaceModel(
    "backstroke-v1", ("tape", "ip", "halted", "printed", "input_cursor")
)


class _Machine:
    """The instruction tape and the instruction pointer."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _Image(code) if isinstance(code, str) else code
        self.state: _State = _initial(self.image)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether the run has ended and the instructions are printed."""
        return self.printed

    def _view(self) -> tuple[object, ...]:
        tape, lo, ip, _, halted = self.state
        cells = persistent.flatten(tape)
        used = [k for k, c in enumerate(cells) if c]
        first = used[0] if used else 0
        last = used[-1] + 1 if used else 0
        return (cells[first:last], ip - lo - first, halted)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        tape, ip, halted = self._view()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            tape=tape,
            ip=ip,
            halted=halted,
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, rendered flat so hashing never recurses."""
        boundary = (*self._view(), self.printed, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Apply one instruction; at exit print the instructions."""
        if self.halted:
            return
        if self.state[4]:
            self._writer.write(self.io, _dump(self.state, self.image))
            self.printed = True
        else:
            self.state = _advance(self.state, self.image)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; allocate state per invocation."""
    image = _Image(require_text_source(source, options, "backstroke"))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program and print its final instructions."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print its final instructions."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
