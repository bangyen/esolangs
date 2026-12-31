r"""Shared interpreter I/O with one cursor for character, token, and line reads.

Character reads return Unicode code points, preserving newlines and unread
text. Numeric reads consume whitespace-delimited integer tokens; string reads
consume one line. Interpreters retain their own cell-width and EOF rules.
Interactive input is line-buffered; ScriptedIO consumes the supplied string
without inserting delimiters. Output is buffered by ScriptedIO.
"""

from __future__ import annotations

import io as _stdlib_io
import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Never

from esolangs.exceptions import ArgumentError, InputExhaustedError
from esolangs.runtime._input import CheckedInput, InputSource, RecordFrame, read_input
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.source_hints import syntax_error

if TYPE_CHECKING:
    from typing import TextIO


def _output_text(value: object) -> str:
    """Render builtin integers in decimal even above Python's digit cap."""
    try:
        return str(value)
    except ValueError:
        if type(value) is int:
            return format_integer(value)
        raise


class IO:
    """Routes interpreter output and input through pluggable primitives.

    Subclasses override :meth:`_read` and :meth:`_write` to change where
    input comes from and where output goes; everything else (the typed
    methods and the newline flag) is shared.
    """

    _input_scan: tuple[str, list[str]] | None = None
    _input_scan_interruptions = 0

    def __init__(self) -> None:
        """Create an IO with no pending prompt newline."""
        self._newline = False
        self._pending = ""
        self._reads = 0
        self._consumed = 0

    def _read(self, prompt: str) -> str:
        return input(prompt)

    def _write(self, value: object) -> None:
        print(_output_text(value), end="")

    def print_str(self, text: str) -> None:
        r"""Write ``text`` as-is, adding no trailing newline of its own.

        ``_newline`` tracks whether the cursor is mid-line, so that a later
        input prompt knows whether to start with a break.  It is derived
        from the text rather than assumed: ``print_str("a\\n")`` ends a line
        as surely as the old ``print_line("a")`` did, and a prompt after it
        must not insert a second break.
        """
        self._write(text)
        if text:
            self._newline = not text.endswith("\n")

    def print_value(self, value: object) -> None:
        """Write a value's text representation without adding a newline."""
        self._write(value)
        self._newline = True

    def print_char(self, char: str) -> None:
        """Write a single character, which may itself be a newline."""
        self._write(char)
        if char:
            self._newline = char != "\n"

    def print_num(self, num: int) -> None:
        """Write a number's decimal representation."""
        self._write(num)
        self._newline = True

    # There is deliberately no ``print_line``.  A trailing newline is a
    # choice about a language's output format, not a default: the
    # interpreters that used to reach for it were, in every case, adding a
    # newline that no spec asked for.  Writing ``print_str(text + "\n")``
    # keeps that decision visible at the call site.

    def input_str(self, prompt: str = "Input: ") -> str:
        """Read one line, preserving any text left by character reads."""
        if self._input_scan is not None:
            del self._input_scan
        prefix = "\n" if self._newline else ""
        before = self.position()
        if self._pending:
            value, self._pending = self._pending.rstrip("\n"), ""
        else:
            value = self._read(prefix + prompt)
        self._newline = False
        self._consumed += max(1, len(value), self.position() - before)
        self._reads += 1
        return value

    def _read_char(self, prompt: str) -> str:
        if not self._pending:
            self._pending = self._read(prompt) + "\n"
        value, self._pending = self._pending[0], self._pending[1:]
        self._consumed += 1
        return value

    def input_char(self, prompt: str = "Input: ") -> int:
        """Read the next Unicode character, including newlines."""
        if self._input_scan is not None:
            del self._input_scan
        prefix = "\n" if self._newline else ""
        value = self._read_char(prefix + prompt)
        self._newline = False
        self._reads += 1
        return ord(value)

    def _peek_char(self, prompt: str) -> str | None:
        if not self._pending:
            self._pending = self._read(prompt) + "\n"
        return self._pending[0]

    @property
    def _pending_input_scan(self) -> tuple[str, str] | None:
        """Return the suspended scan's kind and accepted text for snapshots."""
        if self._input_scan is None:
            return None
        kind, chars = self._input_scan
        return kind, "".join(chars)

    def _resume_input_scan(self, kind: str) -> list[str] | None:
        pending = self._input_scan
        if pending is not None:
            del self._input_scan
            if pending[0] == kind:
                return pending[1]
        return None

    def _suspend_input_scan(self, kind: str, chars: list[str] | None) -> None:
        self._input_scan_interruptions += 1
        if chars is not None:
            self._input_scan = kind, chars

    def input_token(self, prompt: str = "Input: ") -> str:
        """Read one whitespace-delimited token, leaving its delimiter unread."""
        prefix = "\n" if self._newline else ""
        pending = self._resume_input_scan("token")
        token = pending if pending is not None else []
        before = self.progress()
        try:
            next_char = self._peek_char(prefix + prompt)
            if not token:
                while next_char is not None and next_char.isspace():
                    self._read_char(prefix + prompt)
                    next_char = self._peek_char(prefix + prompt)
                if next_char is None:
                    self._read_char(prefix + prompt)
            while next_char is not None and not next_char.isspace():
                token.append(self._read_char(prefix + prompt))
                next_char = self._peek_char(prefix + prompt)
        except EOFError:
            raise
        except BaseException:
            progressed = token or pending is not None or self.progress() != before
            self._suspend_input_scan("token", token if progressed else None)
            raise
        self._newline = False
        self._reads += 1
        return "".join(token)

    def input_num(self, prompt: str = "Input: ") -> int:
        """Read a whitespace-delimited integer from the shared cursor."""
        token = self.input_token(prompt)
        try:
            # ASCII decimal only: Python's int() also took "1_0" and "٣".
            if not re.fullmatch(r"[+-]?[0-9]+", token):
                raise ValueError(token)
            return parse_integer(token)
        except ValueError as exc:
            raise syntax_error(
                f"input must be an integer, got {token!r}",
                "supply a whitespace-separated decimal integer, for example 42",
                error_type=ArgumentError,
            ) from exc

    def input_bit(self, prompt: str = "Input: ") -> int:
        """Read a 0 or 1 character, ignoring surrounding whitespace."""
        pending = self._resume_input_scan("bit")
        before = self.progress()
        try:
            value = chr(self.input_char(prompt))
            while value.isspace():
                value = chr(self.input_char(prompt))
        except EOFError:
            raise
        except BaseException:
            progressed = pending is not None or self.progress() != before
            self._suspend_input_scan("bit", [] if progressed else None)
            raise
        if value not in {"0", "1"}:
            raise syntax_error(
                "input must be a bit",
                ("supply input characters 0 or 1; surrounding whitespace is allowed"),
            )
        return int(value)

    def input_all(self, prompt: str = "Input: ") -> str:
        """Read the remaining character stream through EOF."""
        pending = self._resume_input_scan("all")
        values = pending if pending is not None else []
        try:
            while self._peek_char(prompt) is not None:
                values.append(self._read_char(prompt))
        except EOFError:
            pass
        except BaseException:
            self._suspend_input_scan("all", values or None)
            raise
        self._newline = False
        self._reads += 1
        return "".join(values)

    def progress(self) -> int:
        """Return consumed-input progress, including sources with no cursor."""
        return self._consumed

    def position(self) -> int:
        """Report the input cursor, or 0 for a source with no cursor.

        ``ScriptedIO`` overrides this with the character offset;
        an interactive source has no cursor to report, so the base returns
        0. Use ``progress()`` for state-cycle and growth detection.
        """
        return 0


class _RedirectedIO(IO):
    """Read standalone stdin incrementally, with one prompt per input line."""

    def __init__(self, stream: TextIO | None) -> None:
        super().__init__()
        self._stream = stream
        self._lookahead: str | None = None
        self._line_start = True
        self._offset = 0

    def _prompt(self, prompt: str) -> None:
        if self._line_start:
            print(prompt, end="", flush=True)
            self._line_start = False

    def _read(self, prompt: str) -> str:
        stream = self._stream
        if stream is None:
            raise EOFError("EOF when reading a line")
        self._prompt(prompt)
        chunk = self._lookahead
        self._lookahead = None
        if chunk is None:
            chunk = stream.readline()
        if not chunk:
            raise EOFError("EOF when reading a line")
        chunks = [chunk]
        while not chunk.endswith("\n") and (chunk := stream.readline()):
            chunks.append(chunk)
        line = "".join(chunks)
        self._offset += len(line)
        self._line_start = line.endswith("\n")
        return line[:-1].removesuffix("\r") if self._line_start else line

    def _peek_char(self, prompt: str) -> str | None:
        if self._lookahead is None and self._stream is not None:
            self._prompt(prompt)
            self._lookahead = self._stream.read(1)
        return self._lookahead or None

    def _read_char(self, prompt: str) -> str:
        char = self._peek_char(prompt)
        self._lookahead = None
        if char is None:
            raise EOFError("EOF when reading a line")
        self._offset += 1
        self._consumed += 1
        self._line_start = char == "\n"
        return char

    def position(self) -> int:
        """Return the number of original text characters consumed."""
        return self._offset


class ScriptedIO(IO):
    """An :class:`IO` that reads from a string and captures output.

    Used by :func:`esolangs.run` to drive a program from text, UTF-8 bytes,
    or a readable stream. Streams are consumed once and left open.
    ``_read`` ignores the prompt (matching
    the old patched reader) and raises :class:`EOFError` when input runs
    out; ``_write`` appends to an internal buffer returned by
    :meth:`getvalue`.
    """

    def __init__(self, stdin: InputSource = "") -> None:
        """Snapshot ``stdin`` as text and capture all output internally."""
        super().__init__()
        stdin = read_input(stdin)
        self._supplied = stdin.count("\n") + int(
            bool(stdin) and not stdin.endswith("\n")
        )
        self._source = stdin
        self._offset = 0
        self._line_reads = 0
        self._character_reads = False
        self._past_end = 0
        self._buffer = _stdlib_io.StringIO()

    @property
    def reads(self) -> int:
        """How many successful character, token, line, or whole-stream reads."""
        return self._reads

    @property
    def past_end(self) -> int:
        """How many reads failed at physical or language-defined EOF.

        Counted even though the read raises, because seven languages catch
        that raise and carry on with a value -- and for them this is the
        only record that it happened.  ``reads`` deliberately does not
        include these: it counts successful reads.
        """
        return self._past_end

    @property
    def supplied(self) -> int:
        r"""How many ``\n``-delimited lines were handed to it.

        Only ``\n`` delimits a line: a bare ``\r`` (or ``\v``, ``\f``,
        ...) is line content, not a terminator.  Public so a caller can
        notice the program read fewer than it was given.  Only the
        opposite direction was ever reported, by the exception a read
        past the end raises -- which already carried both numbers.
        """
        return self._supplied

    def _exhausted(self, unit: str) -> Never:
        """Raise for a read past the end, in the unit the reads have used.

        Pure line reads report lines: ``_line_reads`` against ``supplied``.
        Once any character read has happened, the cursor is a character
        offset that no longer aligns to line boundaries, so the error
        reports characters instead: ``_offset`` against the raw source
        length.  The flip is one-way; mixed reads never realign to lines.
        """
        if unit == "line" and self._character_reads:
            unit = "character"
        if unit == "line":
            reads, supplied = self._line_reads, self.supplied
        else:
            reads, supplied = self._offset, len(self._source)
        _input_exhausted(self, reads, supplied, unit=unit)

    def _read(self, _prompt: str) -> str:
        r"""Read one ``\n``-terminated line.

        A ``\r`` immediately before ``\n`` is part of the line terminator.
        Character reads (``_read_char``) deliberately do not
        do this: they return the raw text, ``\\r`` included.  Line reads
        see lines; character reads see characters -- the two views share
        one offset cursor but normalize differently, by design.
        """
        if self._offset == len(self._source):
            self._exhausted("line")
        end = self._source.find("\n", self._offset)
        if end < 0:
            value = self._source[self._offset :]
            self._offset = len(self._source)
        else:
            value = self._source[self._offset : end].removesuffix("\r")
            self._offset = end + 1
        self._line_reads += 1
        return value

    def _read_char(self, _prompt: str) -> str:
        self._character_reads = True
        if self._offset == len(self._source):
            self._exhausted("character")
        value = self._source[self._offset]
        self._offset += 1
        self._consumed += 1
        return value

    def _peek_char(self, _prompt: str) -> str | None:
        if self._offset == len(self._source):
            return None
        return self._source[self._offset]

    def position(self) -> int:
        """Return the character offset shared by line and character reads."""
        return self._offset

    def _write(self, value: object) -> None:
        self._buffer.write(_output_text(value))

    def getvalue(self) -> str:
        """Return everything written so far."""
        return self._buffer.getvalue()


def dump_text(*lines: str) -> str:
    """Join a repo-defined dump's lines, with no newline after the last.

    The dump style is docs/limitations.md's; a halt output the page defines
    keeps the page's own ending and does not come through here.
    """
    return "\n".join(lines)


class _BufferedOutput:
    """Retry a ScriptedIO write from the first character still unwritten."""

    accepted: int | None = None

    def snapshot(self, boundary: tuple[object, ...]) -> tuple[object, ...]:
        """Keep the accepted prefix in the cycle key until the write commits."""
        accepted = self.accepted
        return boundary if accepted is None else (*boundary, accepted)

    def write(
        self, io: IO, text: str, *, first: Callable[[], None] | None = None
    ) -> None:
        """Write the pending suffix and keep its progress if the port fails."""
        if not isinstance(io, ScriptedIO):
            if first is None:
                io.print_str(text)
            else:
                first()
            return
        sent = self.accepted or 0
        if not sent or sent < len(text):
            before = io._buffer.tell()  # noqa: SLF001 - this module owns the buffer
            try:
                if sent == 0 and first is not None:
                    first()
                else:
                    io.print_str(text[sent:])
            except BaseException:
                self.accepted = sent + io._buffer.tell() - before  # noqa: SLF001
                raise
        elif text:
            io._newline = not text.endswith("\n")  # noqa: SLF001 - completed write
        self.accepted = None


def _input_exhausted(io: IO, reads: int, supplied: int, *, unit: str) -> Never:
    """Count and raise a failed request without consuming more input."""
    if isinstance(io, ScriptedIO):
        io._past_end += 1  # noqa: SLF001 - shared EOF path owns the counter
    raise InputExhaustedError(reads, supplied, unit=unit)


def _scripted_io(
    stdin: CheckedInput,
    factory: Callable[[InputSource], ScriptedIO],
    *,
    frame: RecordFrame | None = None,
) -> ScriptedIO:
    """Use the bound reader for standard I/O and the stream for custom factories."""
    if frame is not None:
        return factory(read_input(stdin, frame=frame))
    if isinstance(stdin, str):
        return factory(stdin)
    if factory is ScriptedIO:
        return ScriptedIO(read_input(stdin))
    return factory(stdin.stream)
