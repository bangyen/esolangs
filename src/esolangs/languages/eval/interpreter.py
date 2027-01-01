r"""Interpreter for Eval.

``!`` evaluates a string as a program.  The nested program runs on an
explicit *frame stack*, not Python recursion: ``!`` pushes a frame and
returns, and the next ``step()`` continues inside it.  This keeps nesting
visible to the rest of the library.
One command is one ``step()`` however deep, so the VM's step budget counts
honestly; every intermediate state reaches ``snapshot()``, so the state-cycle
detector can prove a nested loop; and nesting depth is data, so a
self-referential program no longer dies with ``RecursionError``.  Running a
nested program to completion inside its caller's step hid all three.

The frame stack also enables the *ancestor* check.  Endless recursion pushes
a frame per call and pops none, so the whole-state snapshot grows forever and
never repeats -- the unbounded-growth class
:func:`esolangs.vm.run_until_halt_or_cycle` cannot decide.
:func:`esolangs.vm.run_until_halt_or_ancestor` decides it by comparing each
pushed frame against those beneath it via ``frame_entry_key``.  A step prints
at most once, so effects stay in the shell as in every other interpreter here.
The machine takes the program in its constructor and stores the text in the
first frame unparsed, since Eval's commands are one character wide.

Syntax:
    ``0``: push 0.
    `` ` ``: push the index of the stack that is *not* current.
    ``^``: duplicate.
    ``+`` / ``-``: adjust the top.
    ``=``: move a value to the other stack.
    ``;``: pop.
    ``~``: switch stacks.
    ``*``: reverse.
    ``?``: skip the next command on a zero pop.
    ``!``: evaluate the popped string as a program.
    ``.``: pop and print.
    ``"``: stringmode: characters build a string, `` ` `` appends ``"``, and
        the next ``"`` (or the end of the program) pushes it.
    ``'``: as ``"``, with ``"`` added at both ends of the string.

Input/output:
    No input.  ``.`` writes an integer in decimal and a string as is, with
    no separator.

Errors:
    HaltError: Arithmetic on a non-numeric top, ``!`` on a non-string value,
        or a pop or ``^`` on an empty stack.

Decisions:
    * ``?`` skips one character: before a literal it skips the opening quote, since
      the table lists ``"`` as the command "Toggle stringmode" (a clean-room reading
      skips the whole literal; "the next instruction" allows both).
    * ``!`` on an integer is invalid, as a number is no "Eval code" (the
      clean-room reading runs its decimal digits).
    * Characters outside the command table, whitespace included, are
      comments and take no step: the cursor passes them with the command
      before (or on entering a frame).  ``?`` still skips one character, so
      before a comment it skips that comment.
    * The run starts on the left stack.  The page leaves it open, so generated
      programs first move to the left stack from either (generator ``_LEFT``).
    * ``!`` runs on the shared stacks and pointer; a ``?`` at the end of an
      evaluated program skips nothing in its caller.
    * The page's "charmode" is never defined; ``'`` is the only other mode.
    * Pops on an empty stack and arithmetic on a string halt; the page
      defines neither.
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping
from functools import partial
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.eval.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import past_comments
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer

#: The page's command table; every other character is a comment.
COMMANDS = "0`^+-=;~*?!.\"'"

#: A value on a stack: Eval's stacks hold both.
type _Val = int | str

#: One stack as the parts nearer its top and its bottom, each from its own end:
#: ``*`` swaps them, where rebuilding the stack made a loop over it quadratic.
type _Deque = tuple[Stack[_Val], Stack[_Val]]

#: The part of a run the pure layer owns: ``(ptr, (stack0, stack1))`` -- the
#: active stack index and both stacks.  A value, not a record: every
#: transition below returns a new one rather than editing one in place.
#:
#: The code cursor is *not* in here.  Cursors belong to frames: a nested
#: ``!`` gets its own, while the stacks are shared by every frame.
type _Stacks = tuple[_Deque, _Deque]
type _Core = tuple[int, _Stacks]

#: One frame on the call stack: the program it is running and how far in.
#: A plain tuple, rebuilt rather than edited; the frames share their tails, as a
#: step that copied them all made deep recursion quadratic.
type _Frame = tuple[str, int]

#: Every value an Eval command can change: the shared two-stack core and the
#: immutable call-frame stack.  Program text lives in its frame; ports stay
#: in the shell.
type _State = tuple[_Core, Stack[_Frame]]


class _Fault(Exception):  # noqa: N818 - an internal signal, not an error type
    """Raised inside the pure layer for an invalid operation.

    The shell turns it into the :class:`HaltError` the language documents.
    It carries nothing: a step is one command now, so anything printed
    before the fault was printed by an earlier step and is already out.
    A caller never sees this type.
    """


def _pushed(core: _Core, value: _Val) -> _Core:
    """Return ``core`` with ``value`` pushed on the active stack."""
    ptr, stacks = core
    top, bottom = stacks[ptr]
    return _replaced(core, ptr, ((value, top), bottom))


def _replaced(core: _Core, index: int, stack: _Deque) -> _Core:
    """Return ``core`` with ``stack`` for the one at ``index``."""
    ptr, stacks = core
    return ptr, (stack, stacks[1]) if index == 0 else (stacks[0], stack)


def _listed(stack: _Deque) -> tuple[_Val, ...]:
    """Return the values of ``stack``, the bottom first."""
    top, bottom = stack
    return *values(bottom)[::-1], *values(top)


def _popped(core: _Core) -> tuple[_Core, _Val]:
    """Return ``core`` without its top, and the value that was on top.

    An empty stack is an invalid operation.
    """
    ptr, stacks = core
    top, bottom = stacks[ptr]
    if top is None:
        # Half of the other part moves over, so a pop is constant on average.
        items = values(bottom)[::-1]
        middle = len(items) // 2
        top, bottom = from_values(items[middle:]), from_values(items[:middle][::-1])
        if top is None:
            raise _Fault
    value, top = top
    return _replaced(core, ptr, (top, bottom)), value


# The execution model is a pure function over an immutable ``_Core``: the two
# stacks and the active index.  :func:`_iterate` maps a core and a command to
# the next core, and never mutates what it is given.
def _iterate(
    core: _Core, sym: str, ind: int
) -> tuple[_Core, int, _Val | None, str | None]:
    """Execute one command, returning core, index, any output, any call.

    Pure; reaches no ``IO``.  A ``.`` reports the value it would print and a
    ``!`` the program it would enter; the shell prints the one and pushes a
    frame for the other.  Both are ``None`` for every other command.

    ``!`` does *not* run the nested program here: returning it puts it on the
    frame stack, which makes each of its commands a step of its own.
    """
    ptr, stacks = core
    char = sym[ind]
    output: _Val | None = None
    call: str | None = None
    if char == "`":
        core = _pushed(core, 1 - ptr)
    elif char == "^":
        core, value = _popped(core)
        core = _pushed(_pushed(core, value), value)
    elif char == "0":
        core = _pushed(core, 0)
    elif char in "+-":
        core, value = _popped(core)
        if not isinstance(value, int):
            raise _Fault
        core = _pushed(core, value + (1 if char == "+" else -1))
    elif char == ".":
        core, output = _popped(core)
    elif char == "=":
        core, value = _popped(core)
        top, bottom = core[1][1 - ptr]
        core = _replaced(core, 1 - ptr, ((value, top), bottom))
    elif char == ";":
        core, _value = _popped(core)
    elif char == "~":
        core = (ptr ^ 1, stacks)
    elif char == "*":
        top, bottom = stacks[ptr]
        core = _replaced(core, ptr, (bottom, top))
    elif char == "?":
        core, value = _popped(core)
        if not value:
            ind += 1
    elif char == "!":
        core, value = _popped(core)
        if not isinstance(value, str):
            raise _Fault
        call = value
    elif char in "\"'":
        # Search the current frame in place; copying its entire suffix
        # for each literal makes a sequence of short literals quadratic.
        end = sym.find('"', ind + 1)
        if end == -1:
            end = len(sym)
        text = sym[ind + 1 : end].replace("`", '"')
        ind = end
        core = _pushed(core, f'"{text}"' if char == "'" else text)
    return core, ind + 1, output, call


_WORKSPACE_MODEL = WorkspaceModel(
    "eval-v1", ("pointer", "stacks", "frames", "input_cursor")
)


class _Machine:
    """Two stacks with an index choosing the active one, and a frame stack."""

    ptr: int
    io: IO
    sym: str

    def __init__(self, code: str, io: IO) -> None:
        """Build a state running ``code``."""
        self.ptr = 0
        self._stacks: _Stacks = ((None, None), (None, None))
        self.io = io
        self._writer = _BufferedOutput()
        self.sym = code
        start = past_comments(code, 0, COMMANDS)
        self._frames: Stack[_Frame] = ((code, start), None) if code else None

    @property
    def stk(self) -> tuple[tuple[_Val, ...], tuple[_Val, ...]]:
        return _listed(self._stacks[0]), _listed(self._stacks[1])

    @stk.setter
    def stk(self, stacks: tuple[tuple[_Val, ...], tuple[_Val, ...]]) -> None:
        first, second = map(from_values, stacks)
        self._stacks = (first, None), (second, None)

    @property
    def frames(self) -> tuple[_Frame, ...]:
        """The running programs, the innermost last."""
        return values(self._frames)

    @frames.setter
    def frames(self, frames: tuple[_Frame, ...]) -> None:
        self._frames = from_values(frames)

    @property
    def ind(self) -> int:
        """The innermost frame's cursor.

        The outermost frame's cursor when nothing is nested, which is what
        this meant before the frame stack existed.  Past the end once every
        frame has returned, so ``halted`` still reads as it did.
        """
        return self._frames[0][1] if self._frames else len(self.sym)

    @property
    def halted(self) -> bool:
        """Whether every frame has returned."""
        return self._frames is None

    # The VM's language-shaped view: two stacks and an active index, so
    # ``stack`` is whichever one ``ptr`` selects and there are no
    # addressable cells.

    #: ``ip`` is a position, but not one on the source text: a call depth paired with
    #: the innermost cursor.
    #: Declared rather than left to the default so that a tuple nobody has
    #: classified is a missing answer instead of this one.
    ip_shape = "opaque"

    @property
    def ip(self) -> tuple[int, int]:
        """The call depth and the innermost frame's cursor.

        A pair rather than a bare cursor, because a cursor alone no longer
        says where a run is: the same position means different things in
        the top-level program and in a nested one.
        """
        return (len(self.frames), self.ind)

    @property
    def stack(self) -> list[int | str]:
        """The active stack, the one ``ptr`` currently selects.

        Eval's stacks hold strings as well as ints, which the VM's
        ``Sequence[object]`` accepts as it stands.
        """
        return list(_listed(self._stacks[self.ptr]))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        frames = tuple((body, pc) for body, pc in self.frames)
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            pointer=self.ptr,
            stacks=self.stk,
            frames=(
                WorkspaceVariant("pending_output", (frames, accepted))
                if accepted
                else frames
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection.

        The whole frame stack goes in, not just the innermost cursor: two
        runs sitting at the same position in the same nested program go on
        to different places if their callers differ.  That is what lets a
        nested loop be proved rather than merely time out.
        """
        boundary = (self.ptr, self.stk, self.frames, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    @property
    def _state(self) -> _State:
        """The complete changing state at the command boundary."""
        return ((self.ptr, self._stacks), self._frames)

    def _restore(self, state: _State) -> None:
        """Write a pure command transition back onto the machine shell."""
        (self.ptr, self._stacks), self._frames = state

    def frame_entry_key(self, frame: _Frame) -> Hashable:
        """Return what ``frame`` is about to run, for the ancestor check.

        Two frames with equal keys replay each other.  For Eval that is the
        program text and the cursor into it, plus *both stacks*: frames share
        one store, so the same program behaves differently if the values
        beneath it differ.

        The input cursor is included as in other languages, though Eval never
        reads input, so it never varies.

        See :func:`esolangs.vm.run_until_halt_or_ancestor`.
        """
        sym, ind = frame
        return (
            sym,
            ind,
            self.ptr,
            self.stk,
            self.io.progress(),
        )

    def step(self) -> None:
        """Execute one command of the innermost frame.

        One command however deep, so a nested program's commands are steps in
        their own right.  An exhausted frame pops, which is also a step (the
        cost of returning from a call).

        The print and the :class:`HaltError` live here, in the shell.  A step
        prints at most once, so the fault carries no outputs: anything
        printed before it came from an earlier step and is already out.
        """
        core, frames = self._state
        if frames is None:
            return
        (sym, ind), callers = frames
        if ind >= len(sym):
            self._restore((core, callers))
            return
        try:
            core, ind, output, call = _iterate(core, sym, ind)
        except _Fault:
            raise HaltError from None
        if output is not None:
            self._print_value(output)
        frames = (sym, past_comments(sym, ind, COMMANDS)), callers
        if call is not None:
            # The nested program becomes a frame of its own rather than
            # running here, which is what makes its commands steps.
            frames = (call, past_comments(call, 0, COMMANDS)), frames
        self._restore((core, frames))

    def _print_value(self, output: _Val) -> None:
        io = self.io
        if not isinstance(io, ScriptedIO):
            io.print_value(output)
            return
        text = format_integer(output) if isinstance(output, int) else output
        resuming = bool(self._writer.accepted)
        self._writer.write(io, text, first=partial(io.print_value, output))
        if resuming:
            # print_value always leaves the prompt mid-line, even after LF.
            io._newline = True  # noqa: SLF001 - match the typed write on suffix retry


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind source; each IO-bound construction owns fresh runtime state."""
    source = require_text_source(source, options, "eval")

    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Run an Eval program."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run an Eval program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
