r"""/// (Slashalash): a program that rewrites itself until nothing is left.

Syntax and execution:
    The source is consumed from the left.  A plain character is printed, and
    ``\x`` prints ``x``.  ``/pattern/replacement/`` is a rule: it is removed,
    then the leftmost ``pattern`` in the rest of the source is replaced by
    ``replacement``, again and again until none is left, and reading resumes.
    Inside a rule ``\`` escapes one character too.  The run ends when the
    source is empty.

    An incomplete rule halts; an empty pattern diverges.  No stdin is read, so
    EOF does not arise, and no source is invalid, so no ProgramError arises.
"""

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.slashes.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

#: ``(source, rule)``: the unread program, and the ``(pattern, replacement)``
#: being applied to it, or ``None`` while reading.
type _Rule = tuple[str, str]
type _State = tuple[str, _Rule | None]
type _Prefix = Stack[tuple[str, int]]
type _Core = tuple[str, int, _Rule | None, _Prefix]


def _unread(prefix: _Prefix, tail: str) -> str:
    if prefix is None:
        return tail
    parts = [chunk[:end] for chunk, end in values(prefix)]
    parts.append(tail)
    return "".join(parts)


def _field(source: str, at: int) -> tuple[str, int] | None:
    """Read one escaped, slash-terminated field; return it and the next offset."""
    chars: list[str] = []
    while at < len(source):
        char = source[at]
        if char == "/":
            return "".join(chars), at + 1
        if char == "\\":
            at += 1
            if at == len(source):
                return None
            char = source[at]
        chars.append(char)
        at += 1
    return None


def _rule(source: str, cursor: int) -> _Core:
    """Parse the rule after a ``/``; an incomplete one empties the source."""
    first = _field(source, cursor)
    second = None if first is None else _field(source, first[1])
    if first is None or second is None:
        return source, len(source), None, None
    return source, second[1], (first[0], second[0]), None


def _advance(state: _Core) -> tuple[_Core, str]:
    """Return the next source, cursor and rule, plus one character of output."""
    source, cursor, rule, prefix = state
    if rule is not None:
        pattern, replacement = rule
        if not pattern:
            return state, ""  # an empty pattern matches forever
        at = source.find(pattern, cursor)
        if at < 0:
            if prefix is not None:
                source = _unread(prefix, source[cursor:])
                cursor = 0
            return (source, cursor, None, None), ""
        if prefix is None and at - cursor < 256:
            changed = source[cursor:at] + replacement + source[at + len(pattern) :]
            return (changed, 0, rule, None), ""
        # Only the last len(pattern)-1 characters before the edit can
        # participate in a newly formed match across its left edge.
        restart = max(cursor, at - len(pattern) + 1)
        if restart > cursor:
            chunk = source[cursor:restart]
            prefix = (chunk, len(chunk)), prefix
        lead = source[restart:at]
        # A deletion can expose a match one chunk farther left each step.
        needed = len(pattern) - 1 - len(lead)
        if needed and prefix is not None:
            pieces = [lead]
            while needed and prefix is not None:
                (chunk, end), prefix = prefix
                take = min(needed, end)
                pieces.append(chunk[end - take : end])
                if end > take:
                    prefix = (chunk, end - take), prefix
                needed -= take
            lead = "".join(reversed(pieces))
        changed = lead + replacement + source[at + len(pattern) :]
        return (changed, 0, rule, prefix), ""
    if cursor == len(source):
        return state, ""
    char = source[cursor]
    cursor += 1
    if char == "/":
        return _rule(source, cursor), ""
    if char == "\\":
        if cursor == len(source):
            return (source, cursor, None, None), ""
        char = source[cursor]
        cursor += 1
    return (source, cursor, None, None), char


_WORKSPACE_MODEL = WorkspaceModel(
    "slashes-v1", ("source", "pattern", "replacement", "input_cursor")
)


class _Machine:
    """The unread source and the rule being applied to it."""

    ip_shape = "opaque"

    def __init__(self, code: str, io: IO) -> None:
        self._core: _Core = (code, 0, None, None)
        self.io = io
        self._writer = _BufferedOutput()

    @property
    def state(self) -> _State:
        source, cursor, rule, prefix = self._core
        rest = source[cursor:]
        return _unread(prefix, rest), rule

    @state.setter
    def state(self, state: _State) -> None:
        source, rule = state
        self._core = source, 0, rule, None

    @property
    def halted(self) -> bool:
        source, cursor, rule, _ = self._core
        return cursor == len(source) and rule is None

    @property
    def ip(self) -> None:
        return None

    @property
    def memory(self) -> list[int]:
        return [ord(c) for c in self.state[0]]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        source, rule = self.state
        pattern, replacement = rule if rule is not None else (None, "")
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            source=(
                WorkspaceVariant("pending_output", (source, accepted))
                if accepted
                else source
            ),
            pattern=pattern,
            replacement=replacement,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        # Flat, as the ledger's exact workspace bound measures it.
        source, rule = self.state
        boundary = (source, *(rule or (None, "")), self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        next_core, output = _advance(self._core)
        if output:
            self._writer.write(self.io, output)
        self._core = next_core


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind source; each IO-bound construction owns fresh runtime state."""
    source = require_text_source(source, options, "///")

    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Execute /// using literal leftmost rewriting."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute /// using literal leftmost rewriting."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, loader=native_text_source)
