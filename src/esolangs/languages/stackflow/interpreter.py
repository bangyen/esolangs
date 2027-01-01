"""Interpreter for StackFlow.

Syntax:
    A program is Markdown: stack definitions and comments separated by blank
    lines.  A stack definition reads::

        Stack 1
        -------

        Initial contents: `A` `B`

        Rules:

        * `A`: push `A` on 1; push `D` on 2; pop 3
        * `B`: halt

Execution:
    Initial contents are listed tail first: the last is popped first.
    Popping a symbol from a stack runs its rules: pushes, then the stack to
    pop next, or halt.  Execution pops stack 1 first and continues until a
    halt rule.

Input/output:
    No input.  A stack other than the first that no rule pops is an output
    stack: each symbol pushed onto one is printed instead of stored, a
    newline between two.

Errors:
    ProgramError: a program outside the page's syntax, a stack whose tail
        neither halts nor pushes itself back, a stack number out of
        sequence, or a symbol pushed onto a stack with no rule for it.

Decisions:
    * The page leaves the output notation to the implementation; each
      symbol prints as its name, and a newline separates two, so a
      one-symbol answer prints bare.
    * Lines end at LF, CRLF or a lone CR (docs/limitations.md).
    * A program needs at least one stack, and a stack one rule line per
      symbol.
    * A tab in a symbol name is accepted without the page's warning.
    * A symbol name has at least one character: the page's "an arbitrary set
      of printable characters" names no empty symbol, so two backticks with
      nothing between them are rejected.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.languages.stackflow.lifecycle import CAPABILITIES
from esolangs.runtime import persistent
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

#: A stack as a cons list of symbol ids, head first; never empty.
type _Stack = tuple[int, _Stack] | None
#: A rule: pushes as (stack, symbol id), then the stack to pop, None to halt.
type _Rule = tuple[tuple[tuple[int, int], ...], int | None]
#: Stacks, the stack to pop next (None once halted).
type _State = tuple[persistent.Chunked[_Stack], int | None]

_SYMBOL = r"`([^`\\\n\r]+)`"
_HEADER = re.compile(r"Stack (\d+)[ \t]*")
_RULE = re.compile(rf"\*[ ]{_SYMBOL}:[ ](.*?)[ \t]*")
_PUSH = re.compile(rf"push[ ]{_SYMBOL}[ ]on[ ](\d+)")


class _Image:
    """Parsed stacks: symbol names, rules, initial contents and output stacks."""

    def __init__(self, source: str) -> None:
        lines = source_lines(source)
        defined: list[
            tuple[list[str], dict[str, tuple[list[tuple[int, str]], int | None]]]
        ] = []
        at = 0
        while at < len(lines):
            if not lines[at].strip():
                at += 1
                continue
            header = _HEADER.fullmatch(lines[at])
            second = lines[at + 1].rstrip() if at + 1 < len(lines) else ""
            if (
                header
                and second
                and set(second) == {"-"}
                and len(second) == len(lines[at].rstrip())
            ):
                if int(header.group(1)) != len(defined) + 1:
                    raise ProgramError(f"stack {header.group(1)} out of sequence")
                at = self._stack(lines, at, defined)
            else:  # a comment runs to the next blank line
                while at < len(lines) and lines[at].strip():
                    at += 1
        if not defined:
            raise ProgramError("a program needs at least one stack")
        self._link(defined)

    @staticmethod
    def _stack(
        lines: list[str],
        at: int,
        defined: list[
            tuple[list[str], dict[str, tuple[list[tuple[int, str]], int | None]]]
        ],
    ) -> int:
        def line(k: int) -> str:
            return lines[at + k].rstrip() if at + k < len(lines) else ""

        initial = re.fullmatch(rf"Initial contents:((?: {_SYMBOL})+)", line(3))
        if line(2) or line(4) or line(5) != "Rules:" or line(6) or not initial:
            raise ProgramError(f"stack {len(defined) + 1}: malformed definition")
        contents = re.findall(_SYMBOL, initial.group(1))
        rules: dict[str, tuple[list[tuple[int, str]], int | None]] = {}
        k = 7
        while at + k < len(lines) and lines[at + k].strip():
            match = _RULE.fullmatch(lines[at + k].lstrip(" \t"))
            body = match.group(2) if match else ""
            halt = body == "halt"
            shape = re.fullmatch(rf"((?:push {_SYMBOL} on \d+; )*)pop (\d+)", body)
            if not match or not (halt or shape):
                raise ProgramError(f"stack {len(defined) + 1}: malformed rule")
            name = match.group(1)
            if name in rules:
                raise ProgramError(f"stack {len(defined) + 1}: two rules for `{name}`")
            pushes = (
                [(int(s), sym) for sym, s in _PUSH.findall(shape.group(1))]
                if shape
                else []
            )
            target = int(shape.group(3)) if shape else None
            numbers = [s for s, _ in pushes] + ([target] if target is not None else [])
            if len(set(numbers)) != len(numbers):
                raise ProgramError(f"`{name}`: a stack is mentioned twice")
            rules[name] = (pushes, target)
            k += 1
        if not rules:
            raise ProgramError(f"stack {len(defined) + 1}: no rules")
        defined.append((contents, rules))
        return at + k

    def _link(
        self,
        defined: list[
            tuple[list[str], dict[str, tuple[list[tuple[int, str]], int | None]]]
        ],
    ) -> None:
        count = len(defined)
        self.names: list[list[str]] = [list(rules) for _, rules in defined]
        ids = [{name: k for k, name in enumerate(names)} for names in self.names]
        popped = {
            target
            for _, rules in defined
            for _, target in rules.values()
            if target is not None
        }
        #: Output stacks: never popped, and not the first.
        self.output = tuple(s != 0 and s + 1 not in popped for s in range(count))
        self.rules: list[list[_Rule]] = []
        #: Symbols that halt or push themselves back: nothing under one is
        #: ever popped, so pushing one discards the stack (the page's
        #: optimizations).
        self.floor: list[list[bool]] = []
        for s, (contents, rules) in enumerate(defined):
            compiled: list[_Rule] = []
            for name, (pushes, target) in rules.items():
                for t, sym in [
                    *pushes,
                    *([(target, "")] if target is not None else []),
                ]:
                    if not 1 <= t <= count:
                        raise ProgramError(f"`{name}`: no stack {t}")
                    if sym and sym not in ids[t - 1]:
                        raise ProgramError(f"`{sym}` has no rule on stack {t}")
                compiled.append(
                    (
                        tuple((t - 1, ids[t - 1][sym]) for t, sym in pushes),
                        target - 1 if target is not None else None,
                    )
                )
            self.rules.append(compiled)
            self.floor.append(
                [
                    target is None or (s + 1, name) in pushes
                    for name, (pushes, target) in rules.items()
                ]
            )
            for name in contents:
                if name not in ids[s]:
                    raise ProgramError(f"`{name}` has no rule on stack {s + 1}")
            tail_pushes, tail_target = rules[contents[0]]
            if tail_target is not None and (s + 1, contents[0]) not in tail_pushes:
                raise ProgramError(f"stack {s + 1}: its tail neither halts nor returns")
        self.initial: list[_Stack] = []
        for s, (contents, _) in enumerate(defined):
            stack: _Stack = None
            for name in contents:
                stack = (ids[s][name], stack)
            self.initial.append(stack)


def _advance(state: _State, image: _Image) -> tuple[_State, tuple[str, ...]]:
    """Pop the next stack and run the popped symbol's rules.

    Returns the next state and the symbols pushed onto output stacks.
    """
    stacks, current = state
    assert current is not None
    stack = persistent.get(stacks, current)
    assert stack is not None  # the tail rule keeps every stack nonempty
    symbol, rest = stack
    stacks = persistent.put(stacks, current, rest)
    pushes, target = image.rules[current][symbol]
    out = []
    for s, pushed in pushes:
        if image.output[s]:
            out.append(image.names[s][pushed])
        else:
            below = None if image.floor[s][pushed] else persistent.get(stacks, s)
            stacks = persistent.put(stacks, s, (pushed, below))
    return (stacks, target), tuple(out)


def _flat(stack: _Stack) -> tuple[int, ...]:
    out: list[int] = []
    while stack is not None:
        out.append(stack[0])
        stack = stack[1]
    return tuple(out)


_WORKSPACE_MODEL = WorkspaceModel(
    "stackflow-v1", ("stacks", "next", "printed", "input_cursor")
)


class _Machine:
    """The stacks and the stack to pop next."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _Image(code) if isinstance(code, str) else code
        self.state: _State = (persistent.chunked(self.image.initial), 0)
        self.io = io
        self._writer = _BufferedOutput()
        self._printed = False

    @property
    def halted(self) -> bool:
        """Whether a halt rule has run."""
        return self.state[1] is None

    def _view(self) -> tuple[object, ...]:
        stacks, current = self.state
        return (tuple(_flat(s) for s in persistent.flatten(stacks)), current)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        stacks, current = self._view()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            stacks=stacks,
            next=current,
            printed=WorkspaceVariant("pending_output", (accepted,)) if accepted else (),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, rendered flat so hashing never recurses."""
        boundary = (*self._view(), self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Pop one symbol and run its rules."""
        if self.halted:
            return
        self.state, out = _advance(self.state, self.image)
        for name in out:
            # Newlines separate the symbols: a lone answer prints bare.
            self._writer.write(self.io, "\n" + name if self._printed else name)
            self._printed = True


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; allocate state per invocation."""
    image = _Image(require_text_source(source, options, "stackflow"))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program, printing what it pushes onto output stacks."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program, printing what it pushes onto output stacks."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
