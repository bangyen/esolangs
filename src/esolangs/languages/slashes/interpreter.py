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

Decisions:
    * Each substitution replaces the first occurrence and rescans, as the
      page's prose says ("the first occurrence in the text is replaced"):
      ``/aa/ba/aaaa`` prints ``bbba``.  The page's own Python
      (``s.replace``) and Haskell replace every occurrence per pass and give
      ``baba``.
"""

from collections.abc import Mapping
from functools import partial
from math import inf
from typing import Any

from esolangs.languages.slashes.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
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

#: Patterns whose absence is remembered.  A generated program alternates two.
_REMEMBERED = 4
#: Text this short is searched and rebuilt whole, which costs less than tracking it.
_SHORT = 2048
#: Longest text either side of a rewrite kept apart from the source.
_EDITED = 512


def _field(source: str, at: int, end: int) -> tuple[str, int] | None:
    """Read one escaped, slash-terminated field; return it and the next offset."""
    chars: list[str] = []
    while at < end:
        char = source[at]
        if char == "/":
            return "".join(chars), at + 1
        if char == "\\":
            at += 1
            if at == end:
                return None
            char = source[at]
        chars.append(char)
        at += 1
    return None


def _rule(source: str, cursor: int, end: int) -> tuple[_Rule, int] | None:
    """Parse the rule after a ``/`` and where it ends; None if incomplete."""
    first = _field(source, cursor, end)
    second = None if first is None else _field(source, first[1], end)
    if first is None or second is None:
        return None
    return (first[0], second[0]), second[1]


def _advance(
    source: str, cursor: int, end: int
) -> tuple[_Rule | None, str, int] | None:
    """Read one rule or character; return it, what prints and the cursor past it.

    None if ``source`` ends first.  Pure: the text's edits are :class:`_Text`'s.
    """
    if cursor == end:
        return None
    char = source[cursor]
    if char == "/":
        parsed = _rule(source, cursor + 1, end)
        return None if parsed is None else (parsed[0], "", parsed[1])
    if char == "\\":
        cursor += 1
        if cursor == end:
            return None
        char = source[cursor]
    return None, char, cursor + 1


class _Text:
    """The unread source, rewritten in place and searched only where it changed.

    The text is ``left[cursor:end]``, the runs in ``passed``, ``edited``, then
    ``right[start:]``.  Reading takes from the left and rewriting happens at
    ``edited``, so neither copies the rest.

    A rule ends when its pattern is nowhere in the text, and then only a
    rewrite can bring the pattern back.  ``absent`` keeps, for the last few
    such patterns, the ends of the text no rewrite has touched since; the next
    rule with that pattern searches only between them.
    """

    def __init__(self, text: str) -> None:
        self.left, self.cursor, self.end = text, 0, len(text)
        #: Runs a rule has searched, as ``(run, length kept)``; empty between rules.
        self.passed: list[tuple[str, int]] = []
        self.edited = ""
        self.right, self.start = "", 0
        # A position counts from the source's first character: ``left[i]`` is
        # at ``base + i`` and ``edited`` starts at ``at``.  A rewrite moves
        # only the positions after it.
        self.base, self.at = 0, len(text)
        #: Pattern -> the first position touched and the length of the tail not.
        self.absent: dict[str, tuple[float, float]] = {}
        #: The same for the rule being applied.
        self.touched: tuple[float, float] = (inf, inf)

    def __str__(self) -> str:
        return self._joined(self.cursor) + self.edited + self.right[self.start :]

    def _joined(self, at: int) -> str:
        """Return ``left`` from ``at`` and the runs after it."""
        runs = [run[:size] for run, size in self.passed]
        return "".join((self.left[at : self.end], *runs))

    @property
    def empty(self) -> bool:
        return self.cursor == self.end and not (self.passed or self._split)

    @property
    def _split(self) -> bool:
        return bool(self.edited) or self.start < len(self.right)

    def _reset(self, text: str) -> None:
        """Make ``text``, which starts at the cursor, the new ``left``."""
        self.base += self.cursor
        self.left, self.cursor, self.end = text, 0, len(text)
        self.passed.clear()

    def read(self) -> tuple[_Rule | None, str, int]:
        """Return the next rule or character and the cursor past it.

        The caller moves the cursor, once the character has been printed.
        """
        read = _advance(self.left, self.cursor, self.end)
        if read is None and self._split:
            self._reset(str(self))
            self.edited = self.right = ""
            self.start = 0
            self.at = self.base + self.end
            read = _advance(self.left, self.cursor, self.end)
        # An incomplete rule or escape ends the program.
        return (None, "", self.end) if read is None else read

    def rewrite(self, pattern: str, replacement: str) -> bool:
        """Replace the leftmost ``pattern``; False, ending the rule, if none is."""
        left, cursor, end = self.left, self.cursor, self.end
        if end - cursor < _SHORT and not (
            self.passed or self.edited or self.start < len(self.right)
        ):
            # A long text can shrink to this in mid-rule; drop what it tracked.
            self.touched = inf, inf
            if self.absent:
                self.absent.clear()
            found = left.find(pattern, cursor, end)
            if found < 0:
                return False
            text = left[cursor:found] + replacement + left[found + len(pattern) : end]
            self.left, self.cursor, self.base = text, 0, 0
            self.end = self.at = len(text)
            return True
        overlap = len(pattern) - 1
        low, tail = self.absent.get(pattern, (0, 0))
        if self.touched[0] == inf:
            if low == inf:
                self._finish(pattern)
                return False
            first = max(self.cursor, int(low) - self.base - overlap)
            found = self.left.find(pattern, first, self.end)
            if found >= 0:
                rest = self.edited + self.right[self.start :]
                self.right = self.left[found : self.end] + rest
                self.edited, self.start, self.end = "", 0, found
                self.at = self.base + found
        # Text before ``edited`` has been searched, but a match may start in
        # its last ``overlap`` characters, and one may end as far past ``edited``.
        before = self._before(overlap)
        near = before + self.edited + self.right[self.start : self.start + overlap]
        found = near.find(pattern) - len(before)
        if found >= -len(before):
            if found < 0:
                self._drop(-found)
            done, after = self.edited[: max(0, found)], found + len(pattern)
            self.start += max(0, after - len(self.edited))
            rest = self.edited[after:]
        else:
            tail = min(tail, self.touched[1])
            stop = len(self.right) - int(tail)
            found = self.right.find(pattern, self.start, max(0, stop + overlap))
            if found < 0:
                self._finish(pattern)
                return False
            self._pass(self.edited)
            self._pass(self.right[self.start : found])
            self.start = found + len(pattern)
            done = rest = ""
        self.touched = (
            min(self.touched[0], self.at + len(done)),
            min(self.touched[1], len(rest) + len(self.right) - self.start),
        )
        if len(done) > _EDITED:
            self._pass(done)
            done = ""
        if len(rest) > _EDITED:
            self.right, self.start = rest + self.right[self.start :], 0
            rest = ""
        self.edited = done + replacement + rest
        return True

    def _before(self, size: int) -> str:
        """Return the last ``size`` characters before ``edited``, or all there are."""
        pieces: list[str] = []
        for run, end in reversed(self.passed):
            if size <= 0:
                break
            pieces.append(run[max(0, end - size) : end])
            size -= end
        if size > 0:
            pieces.append(self.left[max(self.cursor, self.end - size) : self.end])
        return "".join(reversed(pieces))

    def _drop(self, size: int) -> None:
        """Remove the last ``size`` characters before ``edited``."""
        self.at -= size
        while size and self.passed:
            run, end = self.passed.pop()
            if end > size:
                self.passed.append((run, end - size))
                return
            size -= end
        self.end -= size

    def _pass(self, run: str) -> None:
        if run:
            self.passed.append((run, len(run)))
            self.at += len(run)

    def _finish(self, pattern: str) -> None:
        """Record that ``pattern`` is nowhere, and what its rule touched."""
        low, tail = self.touched
        if low < inf:
            for other, (start, kept) in self.absent.items():
                self.absent[other] = min(start, low), min(kept, tail)
            self.touched = inf, inf
        self.absent.pop(pattern, None)
        if len(self.absent) == _REMEMBERED:
            del self.absent[next(iter(self.absent))]
        self.absent[pattern] = inf, inf
        if self.passed:
            self._reset(self._joined(self.cursor))


_WORKSPACE_MODEL = WorkspaceModel(
    "slashes-v1", ("source", "pattern", "replacement", "input_cursor")
)


class _Machine:
    """The unread source and the rule being applied to it."""

    ip_shape = "opaque"

    def __init__(self, code: str, io: IO) -> None:
        self.state = code, None
        self.io = io
        self._writer = _BufferedOutput()

    @property
    def state(self) -> _State:
        return str(self._text), self._rule

    @state.setter
    def state(self, state: _State) -> None:
        source, self._rule = state
        self._text = _Text(source)

    @property
    def halted(self) -> bool:
        return self._rule is None and self._text.empty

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
        # Flat, as the ledger's workspace evidence measures it.
        source, rule = self.state
        boundary = (source, *(rule or (None, "")), self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        if self._rule is not None:
            pattern, replacement = self._rule
            # An empty pattern matches forever.
            if pattern and not self._text.rewrite(pattern, replacement):
                self._rule = None
        elif not self._text.empty:
            rule, output, cursor = self._text.read()
            if output:
                self._writer.write(self.io, output)
            self._rule, self._text.cursor = rule, cursor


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
