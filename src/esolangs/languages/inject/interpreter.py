"""Interpreter for Inject.

Syntax:
    The state is the program's own text: ``name;`` written once opens a
    block and twice closes it; ``send`` writes a block, ``readto`` overwrites
    it with a stdin line, ``inject`` rewrites it by regex, and ``skip`` is
    the only control flow -- skip the block a next-line label begins, else
    jump to the innermost enclosing block's start, else exit.  ``skipif X``
    (at least one line) and ``skipq X Y`` (equal) are conditional skips.

Execution:
    Running off the end halts.  A rewrite that changes a block's line count moves
    every later line, the executing one included.

Input/output:
    ``readto`` stores the line it reads as one line, even an empty one, and
    at EOF empties the block instead of raising.

Errors:
    ProgramError: a label written a third time, left open, or unknown;
    ``inject`` without ``=`` or without ``/``; ``skip`` with an argument;
    ``skipq`` without two labels.
    HaltError: a malformed ``inject`` regex or replacement; a resize that
    would delete another block's delimiter; a rewrite that would move the
    pointer before the program.

Decisions:
    * Blocks are lists of lines; ``send`` writes them with a newline between
      two lines, its own or an earlier send's, and none after the last, so a
      one-line answer prints bare.  The page says only "Writes the contents
      of the label-block ... to STDOUT"; neither reading makes the wiki cat
      exact for every input (a last line without a newline gains one, or
      one with it loses it).
    * ``readto`` empties the block at EOF: the wiki cat loops while
      ``skipif`` sees "at least one line", so EOF is its only clean exit, and
      it copies blank lines.
    * A label, blank line or non-command line is a no-op (the truth machine
      falls through a bare ``0``).
    * Whitespace around a line is ignored, so an indented ``name;`` is still
      a label.
    * Block structure is fixed at parse; a written-in ``foo;`` is inert.  The
      innermost block is the shortest span.  An ``inject`` that rewrites a
      delimiter's text leaves the block for ``send``, but ``skip`` re-reads
      the line and no longer skips it: ``inject b=a/c`` before ``b; skip a;
      a; b;`` (one command a line) loops.
    * ``inject`` uses :mod:`re` line by line ("Replaces the label-block ...
      according to the regex" names no text form), so an emptied line stays
      a line, and ``R`` is a ``re`` template.
    * The wiki's truth machine has its cases exchanged under its own prose
      (``skipq data 0`` fires on ``0`` and clause 2 loops); the prose is kept
      because the cat example depends on the same "only executes if"
      wording.
"""

import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.languages.inject.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

# A label line is exactly a name and a semicolon; the semicolon is not part
# of the name.  Surrounding whitespace is not significant -- the wiki's own
# examples are written flush left, but nothing keys off the indentation.
_LABEL = re.compile(r"(\w+);")


def _spans(lines: tuple[str, ...]) -> dict[str, tuple[int, int]]:
    """Return each label's ``(begin, end)`` delimiter line numbers.

    A third occurrence, or a block left open, is a syntax error.
    """
    opened: dict[str, int] = {}
    spans: dict[str, tuple[int, int]] = {}
    for i, line in enumerate(lines):
        match = _LABEL.fullmatch(line.strip())
        if match is None:
            continue
        name = match.group(1)
        if name in spans:
            raise syntax_error(
                f"label written more than twice: {name}",
                "use each label exactly twice to open and close its block",
            )
        if name in opened:
            spans[name] = (opened.pop(name), i)
        else:
            opened[name] = i
    if opened:
        raise syntax_error(
            f"unclosed label-block: {min(opened)}",
            "repeat the opening name; to close its label block",
        )
    return spans


#: A label's two delimiter line numbers, by name.
type _Spans = Mapping[str, tuple[int, int]]


class _Image(NamedTuple):
    lines: tuple[str, ...]
    spans: _Spans


def _parse(code: str | list[str]) -> _Image:
    """Retain the initial text and validated label spans."""
    lines = tuple(source_lines(code) or [""]) if isinstance(code, str) else tuple(code)
    return _Image(lines, MappingProxyType(_spans(lines)))


#: One instant of a run: ``(lines, spans, ind, done)`` -- the program text,
#: the label spans over it, the line cursor, and whether ``skip``'s third
#: clause has exited.  A value, not a record: :func:`_advance` returns a new
#: tuple rather than editing one in place.
#:
#: The lines are *in* here because they are the memory: ``readto`` and
#: ``inject`` rewrite the running program, and the spans move with them.
type _State = tuple[tuple[str, ...], _Spans, int, bool]


def _span(spans: _Spans, name: str) -> tuple[int, int]:
    """Return ``name``'s delimiters, rejecting a label that has none."""
    if name not in spans:
        raise syntax_error(
            f"unknown label: {name}",
            "declare a block with this label before referencing it",
        )
    return spans[name]


def _contents(state: _State, name: str) -> list[str]:
    """Return the lines strictly between a label's two delimiters."""
    lines, spans, _, _ = state
    begin, end = _span(spans, name)
    return list(lines[begin + 1 : end])


def _replaced(state: _State, name: str, body: list[str]) -> _State:
    """Return ``state`` with a block's contents overwritten.

    A length change moves the pointer too when the block sits before the
    executing line, or a ``readto`` into an earlier block re-executed itself.
    """
    lines, spans, ind, done = state
    begin, end = _span(spans, name)
    grown = [*lines[: begin + 1], *body, *lines[end:]]
    shift = len(body) - (end - begin - 1)
    if shift and any(
        begin < boundary < end
        for label, endpoints in spans.items()
        if label != name
        for boundary in endpoints
    ):
        raise HaltError("a rewrite cannot remove another block's delimiters")
    if not shift:
        return (tuple(grown), spans, ind, done)
    if begin < ind:
        if ind + shift + 1 < 0:
            raise HaltError("rewrite would move the pointer before the program")
        ind += shift
    # Only positions strictly after the opening delimiter move: an
    # overlapping block that begins earlier keeps its own start and has its
    # end pushed along, which is what keeps the two nestings consistent
    # after a rewrite.
    moved = {
        label: (b + shift * (b > begin), e + shift * (e > begin))
        for label, (b, e) in spans.items()
    }
    return (tuple(grown), MappingProxyType(moved), ind, done)


def _begins_block(state: _State, index: int) -> str | None:
    """Return the label beginning a block at ``index``, if any."""
    lines, spans, _, _ = state
    if index >= len(lines):
        return None
    match = _LABEL.fullmatch(lines[index].strip())
    if match is None:
        return None
    name = match.group(1)
    span = spans.get(name)
    return name if span is not None and span[0] == index else None


def _enclosing(spans: Mapping[str, tuple[int, int]], ind: int) -> list[str]:
    """Return the labels strictly containing ``ind``, innermost first."""
    inside = [n for n, (b, e) in spans.items() if b < ind < e]
    return sorted(inside, key=lambda n: spans[n][1] - spans[n][0])


def _innermost(state: _State) -> str | None:
    """Return the shortest block strictly containing the pointer."""
    _, spans, ind, _ = state
    inside = _enclosing(spans, ind)
    return inside[0] if inside else None


def _skipped(state: _State) -> _State:
    """Return the state after ``skip``'s three-clause jump."""
    lines, spans, ind, _ = state
    ahead = _begins_block(state, ind + 1)
    if ahead is not None:
        return (lines, spans, spans[ahead][1] + 1, False)
    inner = _innermost(state)
    if inner is not None:
        return (lines, spans, spans[inner][0], False)
    return (lines, spans, ind, True)


#: The last k characters: ``...$`` or ``.{k}$``.
_TAIL = re.compile(r"(\.+|\.\{([0-9]{1,9})\})\$")


def _replace_tail(
    pattern: re.Pattern[str], replacement: str, line: str, size: int
) -> str:
    """Substitute a match known to be the last ``size`` characters of ``line``.

    ``sub`` tries ``.{k}`` at every start, k characters each: 0.47 s of a
    16-input row.
    """
    at = len(line) - size
    return line[:at] + pattern.sub(replacement, line[at:])


def _injected(state: _State, rest: str) -> _State:
    """Run ``inject X=S/R``: substitute ``S`` with ``R`` in block ``X``."""
    name, sep, expression = rest.partition("=")
    if not sep:
        raise syntax_error(
            f"inject needs a label and a regex: {rest.rstrip()}",
            "write inject <label>=<regex>/<replacement>",
        )
    # The pattern cannot contain a slash, so the *first* slash is the
    # separator and everything after it is the replacement -- which may
    # itself contain slashes.
    pattern, sep, replacement = expression.partition("/")
    if not sep:
        raise syntax_error(
            f"inject needs a replacement: {rest.rstrip()}",
            ("put / and the replacement after the regex, for example inject data=x/y"),
        )
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        raise HaltError(
            f"invalid regex: {pattern}",
            hint="correct the regex syntax before executing the substitution",
        ) from exc
    tail = _TAIL.fullmatch(pattern)
    size = 0 if tail is None else int(tail[2] or len(tail[1]))
    try:
        body = [
            _replace_tail(compiled, replacement, line, size)
            if 0 < size <= len(line) and "\n" not in line
            else compiled.sub(replacement, line)
            for line in _contents(state, name)
        ]
    except (re.error, IndexError) as exc:
        raise HaltError(f"invalid replacement: {replacement}") from exc
    return _replaced(state, name, body)


# ``src/esolangs/languages/inject/tests/test_inject.py`` runs both truth-machine
# readings.  :func:`_advance` is pure over an immutable ``_State`` whose *lines* are
# state: a rewrite moves every later line, the executing one included.  Output is
# collected (a ``send`` makes many writes); ``readto``'s line arrives as an argument.
def _advance(
    state: _State, line_in: str | None = None
) -> tuple[_State, tuple[str, ...]]:
    """Return the state after one line, and everything it printed.

    Pure; ``send`` reports its lines, ``readto``'s line arrives as ``line_in``.
    """
    lines, spans, ind, done = state
    line = lines[ind].strip()

    # A blank line and a label line are both no-ops: control runs straight
    # through a block's delimiters.
    if not line or _LABEL.fullmatch(line):
        return (lines, spans, ind + 1, done), ()

    command, _, rest = line.partition(" ")
    rest = rest.strip()
    output: tuple[str, ...] = ()

    if command == "send":
        output = tuple(_contents(state, rest))
    elif command == "readto":
        # EOF (``None``) empties the block; a blank line is one empty line.
        state = _replaced(state, rest, [] if line_in is None else [line_in])
        lines, spans, ind, done = state
    elif command == "inject":
        # Keep replacement whitespace, excluding the line terminator.
        source = lines[ind].removesuffix("\n").removesuffix("\r").lstrip()
        _, _, operand = source.partition(" ")
        state = _injected(state, operand.lstrip())
        lines, spans, ind, done = state
    elif command == "skip":
        if rest:
            raise syntax_error(
                f"skip takes no argument: {line}", "write skip with no operands"
            )
        return _skipped(state), output
    elif command == "skipif":
        if len(_contents(state, rest)) >= 1:
            return _skipped(state), output
    elif command == "skipq":
        left, _, right = rest.partition(" ")
        right = right.strip()
        if not left or not right:
            raise syntax_error(
                f"skipq takes two labels: {line}",
                "write skipq <first label> <second label>",
            )
        if _contents(state, left) == _contents(state, right):
            return _skipped(state), output
    # Anything else is a *data* line and executes as a no-op.  This is
    # forced by the wiki's truth machine: on the falling-through branch
    # control jumps the ``data`` block, lands on the ``0`` block's
    # delimiter, and flows through the bare ``0`` inside it.  It is also
    # the language's namesake working as designed -- ``readto`` and
    # ``inject`` write arbitrary text into blocks that control can later
    # flow through, so the dispatch is "a command word runs, everything
    # else is text".

    return (lines, spans, ind + 1, done), output


_WORKSPACE_MODEL = WorkspaceModel(
    "inject-v1",
    ("instruction", "stopped", "lines", "input_cursor", "input_reads", "spans"),
)


class _Machine:
    """The run state: the program's lines, its label spans, and the pointer."""

    eof_is_a_value = True

    def __init__(self, code: str | list[str] | _Image, io: IO) -> None:
        image = code if isinstance(code, _Image) else _parse(code)
        self.lines = list(image.lines)
        self.spans = dict(image.spans)
        self.io = io
        self._writer = _BufferedOutput()
        self._sent_lines = 0
        self._printed = False
        self._input_reads = 0
        self._pending_line: tuple[str | None] | None = None
        self.ind = 0
        self.done = False

    @property
    def halted(self) -> bool:
        return self.done or self.ind >= len(self.lines)

    # The VM's language-shaped view.

    @property
    def memory(self) -> list[int]:
        """Each labelled block's line count, in label order.

        The one numeric view the language can test (``skipif``).
        """
        return [
            self.spans[name][1] - self.spans[name][0] - 1 for name in sorted(self.spans)
        ]

    @property
    def stack(self) -> list[object]:
        """The labels enclosing the cursor, innermost last."""
        return list(reversed(_enclosing(self.spans, self.ind)))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        return _WORKSPACE_MODEL.capture(
            instruction=(
                self.ind
                if (progress := self._send_progress()) is None
                else WorkspaceVariant("pending_send", (self.ind, *progress))
            ),
            stopped=self.done,
            lines=tuple(self.lines),
            input_cursor=self._input_cursor(),
            input_reads=self._input_reads,
            spans=frozenset(self.spans.items()),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # The program text is the memory, so it has to go in whole: a loop
        # that keeps rewriting a block is not a repeat.  The input cursor
        # separates a re-read from a genuine cycle.
        boundary = (
            self.ind,
            self.done,
            tuple(self.lines),
            self._input_cursor(),
            self._input_reads,
            frozenset(self.spans.items()),
        )
        progress = self._send_progress()
        return boundary if progress is None else (*boundary, progress)

    def _input_cursor(self) -> int | WorkspaceVariant:
        cursor = self.io.progress()
        pending = self._pending_line
        return (
            cursor
            if pending is None
            else WorkspaceVariant("pending_input", (cursor, *pending))
        )

    def _send_progress(self) -> tuple[int, int] | None:
        accepted = self._writer.accepted or 0
        return (self._sent_lines, accepted) if self._sent_lines or accepted else None

    @property
    def _state(self) -> _State:
        """The machine's fields as the value the transition works on."""
        return (
            tuple(self.lines),
            MappingProxyType(dict(self.spans)),
            self.ind,
            self.done,
        )

    def _restore(self, state: _State) -> None:
        """Write a transition's result back onto the machine's fields."""
        lines, spans, self.ind, self.done = state
        self.lines = list(lines)
        self.spans = dict(spans)

    def step(self) -> None:
        """Execute one line, advancing the pointer.

        The shell: ``readto``'s line is read before, ``send``'s lines written after.
        """
        # A halted machine ignores a further step, so a caller can drive it
        # without checking first.
        if self.halted:
            return

        line = self.lines[self.ind].strip()
        command, _, _ = line.partition(" ")

        # Keep the acquired line, or EOF, until its rewrite commits.
        line_in = None
        if command == "readto":
            if self._pending_line is None:
                try:
                    line_in = self.io.input_str()
                except EOFError:
                    line_in = None
                self._pending_line = (line_in,)
                self._input_reads += 1
            line_in = self._pending_line[0]

        state, output = _advance(self._state, line_in)
        for text in output[self._sent_lines :]:
            # A newline separates two sent lines: a lone answer prints bare.
            self._writer.write(self.io, "\n" + text if self._printed else text)
            self._printed = True
            self._sent_lines += 1
        self._restore(state)
        self._pending_line = None
        self._sent_lines = 0


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Share parsed source across independently self-modifying runs."""
    if not isinstance(source, (str, list)):
        raise TypeError("inject machines require text or split text source")
    if options:
        raise TypeError("inject machines accept no runtime options")

    image = _parse(source)

    def build(io: IO) -> _Machine:
        return _Machine(image, io)

    return RuntimePlan(build, lambda io: _execute(image, io))


def _execute(code: str | list[str] | _Image, io: IO) -> CompletionReport:
    """Run an Inject program to completion."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str | list[str], io: IO) -> None:
    """Run an Inject program to completion."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
