"""Interpreter for Sonata.

Afarnen's 2010 string-rewriting language.  A program is rules ``lhs->rhs``,
one a line.  The state is one string, initially the input; a step rewrites
it by the first rule, top to bottom, whose left side matches the *whole*
string, and the run halts when no rule matches.  The final string is the
output.

Syntax:
    A caret, then a character naming it, is an s-var: any one character.
    An underscore, then a name character, is an m-var: any substring,
    possibly empty.
    Any other character is itself.  M-vars bind left to right, each to the
    shortest substring that still lets the whole left side match.

Input/output:
    The input, less one trailing newline, is the initial string; the final
    string prints at halt.

Errors:
    ProgramError: a nonblank line with no ``->``, a ``^`` or ``_`` with no
    name after it, a name bound twice on one left side, and a right side
    naming a variable its left side does not bind.

Decisions:
    * A name bound twice on one left side is refused: the page never says
      whether the two must match equal text.
    * A right side may write a variable with either prefix: ``^A`` and
      ``_A`` both copy what ``A`` bound.
    * A side has no escape, so ``^`` and ``_`` cannot be literal; the first
      ``->`` outside a variable ends the left side, and later ones are
      literal.  Whitespace is literal and blank lines are skipped.
    * A step matches the whole string afresh: the page's whole-string match
      leaves no rewrite site to remember.
    * One trailing newline is dropped from the input.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from itertools import groupby
from typing import Any

from esolangs.languages.sonata.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    WorkspaceVariant,
)
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

#: ``(kind, text)``: kind ``"="`` a literal character, ``"^"``/``"_"`` a
#: variable named ``text``.
type _Token = tuple[str, str]
#: Uniform slice view ``(buf, start, end)`` over an immutable ``str``.
type _View = tuple[str, int, int]
type _Text = str | _Chunked

_VIEW_MIN = 4096


@dataclass(frozen=True, slots=True)
class _Chunked:
    """Up to four ``(buf, start, end)`` views with precomputed total length."""

    pieces: tuple[_View, ...]
    length: int
    cache: dict[tuple[int, str], tuple[str, int, int]]


def _flatten(text: _Chunked) -> str:
    return "".join(s[a:b] for s, a, b in text.pieces)


def _startswith_chunked(text: _Chunked, prefix: str, start: int) -> bool:
    plen = len(prefix)
    if plen == 0:
        return True
    pieces = text.pieces
    pos = 0
    idx = 0
    n = len(pieces)
    while idx < n:
        s, a, b = pieces[idx]
        ln = b - a
        if start < pos + ln:
            off = start - pos
            if off + plen <= ln:
                return s.startswith(prefix, a + off)
            break
        pos += ln
        idx += 1
    else:
        return False
    buf: list[str] = []
    need = plen
    while idx < n and need > 0:
        s, a, b = pieces[idx]
        off = start - pos if pos < start else 0
        part = s[a + off : min(b, a + off + need)]
        buf.append(part)
        need -= len(part)
        pos += b - a
        idx += 1
    return "".join(buf) == prefix


def _find_chunked(text: _Chunked, sub: str, start: int, end: int) -> int:
    if not sub:
        return start if start <= end else -1
    slen = len(sub)
    pieces = text.pieces
    find_cache = text.cache
    pos = 0
    for idx, (s, a, b) in enumerate(pieces):
        ln = b - a
        if pos + ln > start and pos < end:
            lo = 0 if start <= pos else start - pos
            hi = ln if end >= pos + ln else end - pos
            s_lo = a + lo
            s_hi = a + hi
            if ln > 512:
                key = (id(s), sub)
                cached = find_cache.get(key)
                if (
                    cached is not None
                    and cached[0] is s
                    and cached[1] <= s_lo
                    and (cached[2] < 0 or cached[2] >= s_lo)
                ):
                    hit_idx = cached[2]
                else:
                    hit_idx = s.find(sub, s_lo)
                    if len(find_cache) > 256:
                        find_cache.clear()
                    find_cache[key] = (s, s_lo, hit_idx)
                if 0 <= hit_idx < s_hi:
                    return pos + (hit_idx - a)
            else:
                hit = s.find(sub, s_lo, s_hi)
                if hit >= 0:
                    return pos + (hit - a)
        if slen > 1 and pos + ln > start and pos + ln < end and idx + 1 < len(pieces):
            ov_start = max(start, pos + ln - slen + 1)
            ov_end = min(end, pos + ln + slen - 1)
            if ov_end - ov_start >= slen:
                frag = "".join(
                    s2[a2:b2] for s2, a2, b2 in _slice_views(text, ov_start, ov_end)
                )
                hit = frag.find(sub)
                if hit >= 0:
                    return ov_start + hit
        pos += ln
        if pos >= end:
            break
    return -1


def _slice_views(text: _Chunked, start: int, end: int) -> list[_View]:
    out: list[_View] = []
    pos = 0
    for s, a, b in text.pieces:
        ln = b - a
        if pos + ln > start and pos < end:
            lo = 0 if start <= pos else start - pos
            hi = ln if end >= pos + ln else end - pos
            out.append((s, a + lo, a + hi))
        pos += ln
        if pos >= end:
            break
    return out


def _pack_views(
    views: list[_View], find_cache: dict[tuple[int, str], tuple[str, int, int]]
) -> _Text:
    if not views:
        return ""
    out: list[_View] = []
    small: list[str] = []
    small_len = 0
    total = 0
    for s, a, b in views:
        ln = b - a
        if ln <= 0:
            continue
        total += ln
        if ln <= 512:
            small.append(s[a:b])
            small_len += ln
        else:
            if small:
                joined = "".join(small)
                out.append((joined, 0, small_len))
                small.clear()
                small_len = 0
            out.append((s, a, b))
    if small:
        joined = "".join(small)
        out.append((joined, 0, small_len))
    if not out:
        return ""
    if len(out) == 1:
        s, a, b = out[0]
        return s[a:b]
    if total <= _VIEW_MIN or len(out) > 4:
        return "".join(s[a:b] for s, a, b in out)
    return _Chunked(tuple(out), total, find_cache)


@dataclass(frozen=True, slots=True)
class _Segment:
    """The fixed-length text between two m-vars: literal runs and s-vars."""

    size: int
    #: The literal run it opens with, for ``str.find``; may be empty.
    lead: str
    #: Its later literal runs and its s-vars, by offset.
    rest: tuple[tuple[int, str], ...]
    chars: tuple[int, ...]

    def at(self, text: _Text, start: int) -> bool:
        """Whether the segment's literals stand at ``start``."""
        if isinstance(text, str):
            if not text.startswith(self.lead, start):
                return False
            for offset, run in self.rest:
                if not text.startswith(run, start + offset):
                    return False
            return True
        if self.lead and not _startswith_chunked(text, self.lead, start):
            return False
        for offset, run in self.rest:
            if not _startswith_chunked(text, run, start + offset):
                return False
        return True

    def find(self, text: _Text, start: int, end: int) -> int:
        """Return the leftmost place it fits in ``text[start:end]``, or -1."""
        last = end - self.size
        if isinstance(text, str):
            while 0 <= start <= last:
                start = text.find(self.lead, start, last + len(self.lead))
                if start < 0 or not self.rest or self.at(text, start):
                    return start
                start += 1
            return -1
        while 0 <= start <= last:
            start = _find_chunked(text, self.lead, start, last + len(self.lead))
            if start < 0 or not self.rest or self.at(text, start):
                return start
            start += 1
        return -1


@dataclass(frozen=True, slots=True)
class _Rule:
    #: The left side cut at its m-vars; they bind the gaps between.
    lhs: tuple[_Segment, ...]
    #: Literal runs and variables, in order: ``(variable, text)``.
    rhs: tuple[tuple[int | None, str], ...]


def _side(text: str, line: str, *, stop_at_arrow: bool) -> tuple[list[_Token], int]:
    """Return a side's tokens and where it ended in ``text``."""
    tokens: list[_Token] = []
    i = 0
    while i < len(text):
        char = text[i]
        if char in "^_":
            if i + 1 >= len(text):
                raise syntax_error(
                    f"Sonata {char!r} names no variable in {line!r}",
                    "write the variable's name after it, for example ^A",
                )
            tokens.append((char, text[i + 1]))
            i += 2
        elif stop_at_arrow and text.startswith("->", i):
            return tokens, i
        else:
            tokens.append(("=", char))
            i += 1
    return tokens, i


def _segment(tokens: list[_Token]) -> _Segment:
    """Cut a side with no m-var into literal runs and s-var offsets."""
    runs: list[tuple[int, str]] = []
    start = 0
    for literal, group in groupby(tokens, key=lambda token: token[0] == "="):
        run = "".join(text for _, text in group)
        if literal:
            runs.append((start, run))
        start += len(run)
    lead = runs.pop(0)[1] if runs and not runs[0][0] else ""
    chars = tuple(at for at, (kind, _) in enumerate(tokens) if kind == "^")
    return _Segment(len(tokens), lead, tuple(runs), chars)


@lru_cache(maxsize=512)
def _rule(line: str) -> _Rule:
    """Compile one ``lhs->rhs`` line."""
    lhs, end = _side(line, line, stop_at_arrow=True)
    if end >= len(line):
        raise syntax_error(
            f"a Sonata rule needs '->': {line!r}", "write rules as lhs->rhs"
        )
    rhs, _ = _side(line[end + 2 :], line, stop_at_arrow=False)
    names: dict[str, int] = {}
    pieces: list[list[_Token]] = [[]]
    for kind, text in lhs:
        if kind == "_":
            pieces.append([])
        else:
            pieces[-1].append((kind, text))
        if kind == "=":
            continue
        if text in names:
            raise syntax_error(
                f"Sonata variable {text!r} is bound twice in {line!r}",
                "give each variable on a left side its own name",
            )
        names[text] = len(names)
    out: list[tuple[int | None, str]] = []
    for kind, text in rhs:
        if kind == "=":
            out.append((None, text))
        elif text in names:
            out.append((names[text], ""))
        else:
            raise syntax_error(
                f"Sonata variable {text!r} is not bound on the left of {line!r}",
                "use only variables the left side binds",
            )
    return _Rule(tuple(map(_segment, pieces)), tuple(out))


def _parse(code: str) -> tuple[_Rule, ...]:
    lines = source_lines(code)
    return tuple(_rule(line) for line in lines if line.strip())


def _match(lhs: tuple[_Segment, ...], text: str) -> list[slice] | None:
    """Return what each variable binds when ``lhs`` matches all of ``text``.

    The first and last segments stand at the ends and every other at its
    leftmost fit, so each m-var is the shortest the ones before it allow.  A
    regex's ``.*?`` binds the same but tests every character in turn:
    ``str.find`` took a 16-input row from 9.3 s to 0.22 s.
    """
    first, last = lhs[0], lhs[-1]
    end = len(text) - last.size
    if len(lhs) == 1:
        if end or not first.at(text, 0):
            return None
    elif first.size > end or not first.at(text, 0) or not last.at(text, end):
        return None
    bound = [slice(at, at + 1) for at in first.chars]
    after = first.size
    for index in range(1, len(lhs)):
        segment = lhs[index]
        start = end if segment is last else segment.find(text, after, end)
        if start < 0:
            return None
        bound.append(slice(after, start))
        bound.extend(slice(start + at, start + at + 1) for at in segment.chars)
        after = start + segment.size
    return bound


def _match_chunked(
    lhs: tuple[_Segment, ...], text: _Chunked
) -> list[tuple[int, int]] | None:
    first, last = lhs[0], lhs[-1]
    end = text.length - last.size
    if len(lhs) == 1:
        if end or not first.at(text, 0):
            return None
    elif (
        first.size > end
        or (first.size and not first.at(text, 0))
        or (last.size and not last.at(text, end))
    ):
        return None
    bound = [(at, at + 1) for at in first.chars]
    after = first.size
    for index in range(1, len(lhs)):
        segment = lhs[index]
        start = end if segment is last else segment.find(text, after, end)
        if start < 0:
            return None
        bound.append((after, start))
        bound.extend((start + at, start + at + 1) for at in segment.chars)
        after = start + segment.size
    return bound


def _advance_chunked(
    rules: tuple[_Rule, ...],
    text: _Chunked,
    find_cache: dict[tuple[int, str], tuple[str, int, int]],
) -> _Text | None:
    p0_s, p0_a, p0_b = text.pieces[0]
    p0_len = p0_b - p0_a
    for rule in rules:
        lead = rule.lhs[0].lead
        if lead:
            if p0_len >= len(lead):
                if not p0_s.startswith(lead, p0_a):
                    continue
            elif not _startswith_chunked(text, lead, 0):
                continue
        bound = _match_chunked(rule.lhs, text)
        if bound is not None:
            views: list[_View] = []
            for name, part in rule.rhs:
                if name is None:
                    if part:
                        views.append((part, 0, len(part)))
                else:
                    lo, hi = bound[name]
                    if lo < hi:
                        views.extend(_slice_views(text, lo, hi))
            return _pack_views(views, find_cache)
    return None


def _advance(rules: tuple[_Rule, ...], text: str) -> str | None:
    """Return the string after one rewrite, or ``None`` when none applies."""
    for rule in rules:
        if not text.startswith(rule.lhs[0].lead):
            continue
        bound = _match(rule.lhs, text)
        if bound is not None:
            return "".join(
                part if name is None else text[bound[name]] for name, part in rule.rhs
            )
    return None


_WORKSPACE_MODEL = WorkspaceModel("sonata-v1", ("text", "stopped", "rendered"))


class _Machine:
    """The rules, the string, and whether the run is over."""

    #: The state is a string; ``ip`` is its length.
    ip_shape = "opaque"

    def __init__(self, code: str | tuple[_Rule, ...], io: IO) -> None:
        self.io = io
        self.rules = _parse(code) if isinstance(code, str) else code
        text = io.input_all()
        self.text = text.removesuffix("\n")
        self._chunked: _Chunked | None = None
        self._find_cache: dict[tuple[int, str], tuple[str, int, int]] = {}
        self.halted = False
        self.rendered = False
        self._writer = _BufferedOutput()

    def _materialize(self) -> str:
        if self._chunked is not None:
            self.text = _flatten(self._chunked)
            self._chunked = None
        return self.text

    @property
    def ip(self) -> tuple[int, ...]:
        """The string's length."""
        return (self._chunked.length if self._chunked is not None else len(self.text),)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            text=self._materialize(),
            stopped=self.halted,
            rendered=(
                self.rendered
                if accepted is None
                else WorkspaceVariant("pending_output", (accepted,))
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (self._materialize(), self.halted, self.rendered)
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Rewrite once; the step that finds no rule prints and halts."""
        if self.rendered:
            return
        if not self.halted and self._writer.accepted is None:
            if self._chunked is not None:
                nxt = _advance_chunked(self.rules, self._chunked, self._find_cache)
                if nxt is not None:
                    if isinstance(nxt, _Chunked):
                        self._chunked = nxt
                    else:
                        self._chunked = None
                        self.text = nxt
                    return
                self._materialize()
            elif len(self.text) <= _VIEW_MIN:
                text = _advance(self.rules, self.text)
                if text is not None:
                    self.text = text
                    return
            else:
                for rule in self.rules:
                    if not self.text.startswith(rule.lhs[0].lead):
                        continue
                    bound = _match(rule.lhs, self.text)
                    if bound is not None:
                        views: list[_View] = []
                        for name, part in rule.rhs:
                            if name is None:
                                if part:
                                    views.append((part, 0, len(part)))
                            else:
                                sl = bound[name]
                                if sl.start < sl.stop:
                                    views.append((self.text, sl.start, sl.stop))
                        nxt = _pack_views(views, self._find_cache)
                        if isinstance(nxt, _Chunked):
                            self._chunked = nxt
                            self.text = ""
                            return
                        self.text = nxt
                        return
        if isinstance(self.io, ScriptedIO):
            self._writer.write(self.io, self.text)
        else:
            self.halted = True
            self.io.print_str(self.text)
        self.halted = self.rendered = True


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "sonata")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[_Rule, ...], io: IO) -> CompletionReport:
    """Run a Sonata program on its input and print the final string."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Sonata program on its input and print the final string."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
