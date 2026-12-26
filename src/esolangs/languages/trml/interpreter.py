"""Run Trml's semicolon-delimited term declarations and rewrite rules.

Syntax:
    The text after `$` is the object program.

Execution:
    Steps replace the leftmost matching span.

Input/output:
    The final text is written once when no rule matches. Trml reads no stdin.

Errors:
    ProgramError: no ``$`` or two; an empty statement; a replacement variable
    its left side does not bind; nested parentheses.

Decisions:
    A metavariable matches a nonempty declared term. If a split is
    ambiguous, try shortest bindings first. Repeat names must bind the
    same text. Only description whitespace is explicitly ignored by the
    spec; object text uses the same whitespace-insensitive reading.

    "Applied from left to right and from first appearing to last
    appearing" is read position first: the leftmost match wins and rule
    order breaks a tie at one position (``a;b;d;e;b:d;ab:e;$ab`` gives
    ``e``, not ``ad``).

    A rule matches any span, not only a subterm, and the object text is not
    checked against the declarations.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.trml.grammar import (
    Chart,
    Heads,
    Rule,
    Terms,
    Variable,
    matches,
    parse,
)
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import Completion, CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime.io import IO

_WORKSPACE_MODEL = WorkspaceModel("trml-v1", ("text", "halted"))


#: The terms, the rules, which rules can begin where, the text they can begin
#: with, and the object text.
type _Program = tuple[Terms, tuple[Rule, ...], Heads, re.Pattern[str], str]


def _load(source: str) -> _Program:
    """Parse a program and index its terms and rules, once for every run."""
    terms, rules, text = parse(source)
    heads = Heads([before for before, _ in rules])
    return Terms(terms), rules, heads, heads.starts(), text


def _advance(
    text: str,
    terms: Terms,
    rules: tuple[Rule, ...],
    heads: Heads,
    starts: re.Pattern[str],
) -> str | None:
    """Return the next object text or signal normal form.

    ``starts`` finds where a rule can start, so other places cost no matching,
    and ``heads`` which rules can.
    """
    chart = Chart(terms, text)
    start = -1
    while (head := starts.search(text, start + 1)) is not None:
        start = head.start()
        for order in heads.at(text, start):
            before, after = rules[order]
            match = next(matches(before, text, start, chart), None)
            if match is not None:
                end, bindings = match
                replacement = "".join(
                    bindings[part] if isinstance(part, Variable) else part
                    for part in after
                )
                return text[:start] + replacement + text[end:]
    return None


class _Machine:
    """Keep immutable object text as the cycle-detection state."""

    def __init__(
        self,
        terms: Terms,
        rules: tuple[Rule, ...],
        heads: Heads,
        starts: re.Pattern[str],
        text: str,
        io: IO,
    ) -> None:
        self._terms = terms
        self._rules = rules
        self._heads = heads
        self._starts = starts
        self.text = text
        self.io = io
        self.halted = False

    def snapshot(self) -> tuple[object, ...]:
        """Expose the state used for cycle detection."""
        return (self.text, self.halted)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the current object text and completion flag."""
        return _WORKSPACE_MODEL.capture(text=self.text, halted=self.halted)

    def step(self) -> None:
        """Rewrite once or print the normal form and halt."""
        if self.halted:
            return
        result = _advance(
            self.text, self._terms, self._rules, self._heads, self._starts
        )
        if result is None:
            self.io.print_str(self.text)
            self.halted = True
        else:
            self.text = result


def _execute(program: _Program, io: IO) -> CompletionReport:
    return drive(_Machine(*program, io), policy=Completion.HALTED)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse text once and bind each invocation to fresh state."""
    if not isinstance(source, str):
        raise TypeError("Trml requires text source")
    if options:
        raise TypeError("Trml accepts no runtime options")
    program = _load(source)
    return RuntimePlan(partial(_Machine, *program), partial(_execute, program))


def complete(code: str, io: IO) -> CompletionReport:
    """Run the parsed source and report its halt."""
    return _execute(_load(code), io)


def run(code: str, io: IO) -> None:
    """Normalize the object text and print it."""
    complete(code, io)


if __name__ == "__main__":
    script_main(run)
