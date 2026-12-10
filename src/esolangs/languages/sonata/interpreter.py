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


@dataclass(frozen=True, slots=True)
class _Segment:
    """The fixed-length text between two m-vars: literal runs and s-vars."""

    size: int
    #: The literal run it opens with, for ``str.find``; may be empty.
    lead: str
    #: Its later literal runs and its s-vars, by offset.
    rest: tuple[tuple[int, str], ...]
    chars: tuple[int, ...]

    def at(self, text: str, start: int) -> bool:
        """Whether the segment's literals stand at ``start``."""
        if not text.startswith(self.lead, start):
            return False
        for offset, run in self.rest:  # noqa: SIM110 - all() costs a frame per call
            if not text.startswith(run, start + offset):
                return False
        return True

    def find(self, text: str, start: int, end: int) -> int:
        """Return the leftmost place it fits in ``text[start:end]``, or -1."""
        last = end - self.size
        while 0 <= start <= last:
            start = text.find(self.lead, start, last + len(self.lead))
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
    lines = code.replace("\r\n", "\n").split("\n")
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
        self.halted = False
        self.rendered = False
        self._writer = _BufferedOutput()

    @property
    def ip(self) -> tuple[int, ...]:
        """The string's length."""
        return (len(self.text),)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            text=self.text,
            stopped=self.halted,
            rendered=(
                self.rendered
                if accepted is None
                else WorkspaceVariant("pending_output", (accepted,))
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (self.text, self.halted, self.rendered)
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Rewrite once; the step that finds no rule prints and halts."""
        if self.rendered:
            return
        if not self.halted and self._writer.accepted is None:
            text = _advance(self.rules, self.text)
            if text is not None:
                self.text = text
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
