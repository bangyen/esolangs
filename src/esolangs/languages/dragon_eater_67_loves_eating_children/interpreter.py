"""Interpreter for !dragon!eater!67!loves!eating!children!.

Every value is a queue of queues.  The cursor sits in the empty start queue;
each command acts on the current queue, and the run ends after the last
command.

Syntax:
    ``^`` move up to the parent queue; ``v`` move into the front queue
    ``!`` enqueue an empty queue; ``,`` dequeue and discard the front
    ``.`` dequeue the front and enqueue it; ``:`` ... enqueue it twice
    ``;`` dequeue two and enqueue them in reverse order
    ``[`` if the front queue is empty, jump past the matching ``]``
    ``]`` jump back to the matching ``[``

Input/output:
    No input.  At halt the whole state prints: the outermost queue reached
    (the start queue unless ``^`` left it) in brackets, ``Queue: [[]]`` for
    a queue holding one empty queue, then ``Pointer: 1``, how many levels
    below it the current queue sits.

Errors:
    ProgramError: an unmatched bracket.
    HaltError: ``,`` ``.`` ``:`` ``;`` ``v`` or ``[`` on too few queues.

Decisions:
    * The parent of the start queue holds it at the front: the page's
      infinite-loop example ``!^[]`` loops only if that front is non-empty.
      Ancestors are created as ``^`` reaches them.
    * ``:`` enqueues two equal, independent queues.  Shared queues would
      give one queue two parents, leaving ``^`` undefined.
    * ``;`` enqueues the second queue dequeued, then the first.
    * ``[`` on an empty current queue is an error, as dequeuing one is.
    * Any other character is skipped and takes no step, the page's rule since
      revision 205893.
    * As printed, two of the page's examples miss their stated results: A+B
      leaves two ones, Fibonacci halts after one pass.  A+B adds with ``^``
      before its loop and its body's last two ``,`` as ``.``.
    * The page has no I/O, so the final state is this package's output: the
      queues, as ``Queue:``, the page's one "data type", and the "current
      queue".  Brackets are the queue's own notation, so they cannot mark
      it; a ``Pointer:`` line follows instead.  Entering one with ``v``
      takes the front queue and ``^`` puts it back at the front, so the
      current queue is always the front of the front ..., and its depth
      below the printed queue says where it is.  The instruction pointer is not
      printed: the run halts when it leaves the program, so a halted run
      has no position left to resume from (67tag's, at a repeated pass
      boundary, is where the loop resumes, and prints).
    * An unmatched bracket rejects the program; the page is silent.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.dragon_eater_67_loves_eating_children.lifecycle import (
    CAPABILITIES,
)
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

#: A persistent banker's queue: a front cons list and a reversed back one,
#: the front empty only when the queue is.  Values are shared, never mutated,
#: so ``:`` copies in O(1).  Deep values are never hashed or compared with
#: ``==``: CPython recurses on nested tuples and crashed at depth 2,000,000.
type _Cons = tuple[_Queue, _Cons] | None
type _Queue = tuple[_Cons, _Cons]
#: Parents of the current queue, nearest first, each without its front.
type _Context = tuple[_Queue, _Context] | None
type _State = tuple[int, _Queue, _Context]
type _Image = tuple[str, tuple[int, ...], tuple[int, ...]]

_EMPTY: _Queue = (None, None)
_COMMANDS = "^v!,.:;[]"


def _parse(source: str) -> _Image:
    """Return commands, paired bracket indices and original source offsets."""
    code: list[str] = []
    offsets: list[int] = []
    pairs: list[int] = []
    stack: list[int] = []
    for offset, c in enumerate(source):
        if c not in _COMMANDS:
            continue
        i = len(code)
        code.append(c)
        offsets.append(offset)
        pairs.append(i)
        if c == "[":
            stack.append(i)
        elif c == "]":
            if not stack:
                raise syntax_error("unmatched ]", "pair each [ with ]")
            j = stack.pop()
            pairs[j], pairs[i] = i, j
    if stack:
        raise syntax_error("unmatched [", "pair each [ with ]")
    return "".join(code), tuple(pairs), tuple(offsets)


def _reverse(cons: _Cons) -> _Cons:
    out: _Cons = None
    while cons is not None:
        head, cons = cons
        out = (head, out)
    return out


def _push(queue: _Queue, item: _Queue) -> _Queue:
    front, back = queue
    return ((item, None), None) if front is None else (front, (item, back))


def _pop(queue: _Queue, c: str) -> tuple[_Queue, _Queue]:
    """Return the front queue and the rest; HaltError when empty."""
    front, back = queue
    if front is None:
        raise HaltError(f"{c} on an empty queue")
    head, rest = front
    if rest is None:
        return head, (_reverse(back), None)
    return head, (rest, back)


def _advance(state: _State, code: str, pairs: tuple[int, ...]) -> _State:
    """Execute one command and return the next state."""
    ind, focus, context = state
    c = code[ind]
    if c == "!":
        focus = _push(focus, _EMPTY)
    elif c == ",":
        focus = _pop(focus, c)[1]
    elif c == ".":
        item, focus = _pop(focus, c)
        focus = _push(focus, item)
    elif c == ":":
        item, focus = _pop(focus, c)
        focus = _push(_push(focus, item), item)
    elif c == ";":
        first, focus = _pop(focus, c)
        second, focus = _pop(focus, c)
        focus = _push(_push(focus, second), first)
    elif c == "v":
        focus, rest = _pop(focus, c)
        context = (rest, context)
    elif c == "^":
        if context is None:
            focus = ((focus, None), None)
        else:
            rest, context = context
            focus = ((focus, rest[0]), rest[1])
    elif c == "[":
        # Peek without popping: a pop may reverse the back list on every test.
        front = focus[0]
        if front is None:
            raise HaltError("[ on an empty queue")
        if front[0][0] is None:
            ind = pairs[ind]
    else:  # "]": land on the "[" so it tests again
        return (pairs[ind], focus, context)
    return (ind + 1, focus, context)


def _items(queue: _Queue) -> list[_Queue]:
    front, back = queue
    out: list[_Queue] = []
    while front is not None:
        head, front = front
        out.append(head)
    tail: list[_Queue] = []
    while back is not None:
        head, back = back
        tail.append(head)
    out.extend(reversed(tail))
    return out


def _render(queue: _Queue) -> str:
    """Return ``queue`` in brackets without recursion."""
    out: list[str] = []
    todo: list[_Queue | str] = [queue]
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        out.append("[")
        todo.append("]")
        todo.extend(reversed(_items(item)))
    return "".join(out)


def _frames(context: _Context) -> tuple[str, ...]:
    out: list[str] = []
    while context is not None:
        rest, context = context
        out.append(_render(rest))
    return tuple(out)


def _root(focus: _Queue, context: _Context) -> _Queue:
    """Return the outermost queue reached, every parent restored."""
    while context is not None:
        rest, context = context
        focus = ((focus, rest[0]), rest[1])
    return focus


def _dump(focus: _Queue, context: _Context) -> str:
    """Return the outermost queue reached, then the current queue's depth."""
    depth, up = 0, context
    while up is not None:
        depth, up = depth + 1, up[1]
    return dump_text(f"Queue: {_render(_root(focus, context))}", f"Pointer: {depth}")


_WORKSPACE_MODEL = WorkspaceModel(
    "dragon-eater-v1", ("instruction", "queue", "parents", "printed", "input_cursor")
)


class _Machine:
    """The current queue, its parents and the source cursor."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.code, self.pairs, self.offsets = (
            _parse(code) if isinstance(code, str) else code
        )
        self.state: _State = (0, _EMPTY, None)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether the run has passed the last command and dumped its queue."""
        return self.printed

    @property
    def ip(self) -> int | None:
        """The source offset of the next command, or None at the dump."""
        i = self.state[0]
        return self.offsets[i] if i < len(self.offsets) else None

    def _view(self) -> tuple[int, str, tuple[str, ...]]:
        ind, focus, context = self.state
        return ind, _render(focus), _frames(context)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        ind, queue, parents = self._view()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=ind,
            queue=queue,
            parents=parents,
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
        """Execute a command, or dump the outermost queue after the last one."""
        if self.halted:
            return
        ind, focus, context = self.state
        if ind >= len(self.code):
            self._writer.write(self.io, _dump(focus, context))
            self.printed = True
        else:
            self.state = _advance(self.state, self.code, self.pairs)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed commands and allocate state per invocation."""
    source = require_text_source(
        source, options, "dragon_eater_67_loves_eating_children"
    )
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program and dump its outermost queue."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and dump its outermost queue."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
