"""Interpreter for Thing of Shock.

A directed graph whose nodes each hold a shock counter, updated together
each tick: a node in shock (counter above 0) decrements, and one whose
counter was 1 sends eureka along its out-edges; a calm node (counter 0)
sets its counter to the eureka it receives.  The source describes the
graph, its starting counters and the reads; the run halts after the
last read.

Commands (one a line; words separate by whitespace):
    ``a b -> c d``   the page's format: an edge from each left node to
                     each right one; nodes exist once mentioned
    ``a b = k``      start each listed node's counter at ``k`` (else 0)
    ``a @ t``        print node ``a``'s counter at tick ``t``
    ``#comment``     a line whose first word starts with ``#``

Input/output:
    No stdin is read.  Each read prints its counter in decimal, a newline
    between reads, in tick order and then source order.  Tick 0 is the
    start.

Errors:
    ProgramError: A line of none of these forms, a counter set twice, a
        word starting with ``#`` after the first, or a non-decimal count.

Decisions:
    * "You may set the original shock counter of each node.  You may
      read every nodes counter anytime." gives the I/O and not its
      syntax; "you can use any way to describe the graph" lets the
      source carry both, in lines shaped like the page's edge lines.
    * Eureka goes to the sender's out-neighbours, once an edge: the page
      describes a directed graph, and repeating an edge adds nothing.
    * A node in shock discards the eureka it receives that tick, as the
      rules give it to calm nodes only; a node at 1 ignores its own.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.languages.thing_of_shock.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

#: Out-neighbours by node index, the starting counters, each node's name,
#: and the reads ``(tick, node)`` in print order.
type _Image = tuple[
    tuple[tuple[int, ...], ...],
    tuple[int, ...],
    tuple[str, ...],
    tuple[tuple[int, int], ...],
]

_RESERVED = frozenset({"->", "=", "@"})

_WORKSPACE_MODEL = WorkspaceModel(
    "thing-of-shock-v1", ("tick", "counters", "input_cursor")
)


def _error(message: str) -> ValueError:
    return syntax_error(
        message,
        "write a b -> c, a b = 3, a @ 7 or #comment, one a line",
        error_type=ProgramError,
    )


def _count(word: str) -> int:
    if not (word.isascii() and word.isdigit()):
        raise _error(f"Thing of Shock count is not a decimal integer: {word!r}")
    return int(word)


def _parse(code: str) -> _Image:
    """Lower source to adjacency, starting counters, names and reads."""
    index: dict[str, int] = {}
    edges: list[set[int]] = []
    counters: dict[int, int] = {}
    reads: list[tuple[int, int]] = []

    def nodes(words: list[str]) -> list[int]:
        for word in words:
            if word in _RESERVED or word.startswith("#"):
                raise _error(f"Thing of Shock node name {word!r} is reserved")
            if word not in index:
                index[word] = len(edges)
                edges.append(set())
        return [index[word] for word in words]

    for line in code.splitlines():
        words = line.split()
        if not words or words[0].startswith("#"):
            continue
        if words.count("->") == 1 and words[0] != "->" and words[-1] != "->":
            arrow = words.index("->")
            sources, targets = nodes(words[:arrow]), nodes(words[arrow + 1 :])
            for source in sources:
                edges[source].update(targets)
        elif len(words) >= 3 and words[-2] == "=":
            value = _count(words[-1])
            for node in nodes(words[:-2]):
                if node in counters:
                    raise _error(f"Thing of Shock counter set twice: {line.strip()!r}")
                counters[node] = value
        elif len(words) == 3 and words[1] == "@":
            reads.append((_count(words[2]), nodes(words[:1])[0]))
        else:
            raise _error(f"Thing of Shock cannot read the line {line.strip()!r}")
    reads.sort(key=lambda read: read[0])  # stable: source order within a tick
    return (
        tuple(tuple(sorted(targets)) for targets in edges),
        tuple(counters.get(node, 0) for node in range(len(edges))),
        tuple(index),
        tuple(reads),
    )


def _advance(
    counters: tuple[int, ...], edges: tuple[tuple[int, ...], ...]
) -> tuple[int, ...]:
    """Return the counters one tick later.

    Only nodes at 1 send, so a tick costs the counters plus their edges.
    """
    received = [0] * len(counters)
    for node, value in enumerate(counters):
        if value == 1:
            for target in edges[node]:
                received[target] += 1
    return tuple(
        value - 1 if value else received[node] for node, value in enumerate(counters)
    )


class _Machine:
    """The counters and the tick; one step serves a tick's reads, then ticks."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self.edges, self.counters, self.names, self.reads = (
            _parse(code) if isinstance(code, str) else code
        )
        self.tick = 0
        self.served = 0
        self.last = self.reads[-1][0] if self.reads else -1

    @property
    def halted(self) -> bool:
        return self.tick > self.last

    @property
    def ip(self) -> int:
        return self.tick

    @property
    def memory(self) -> list[int]:
        return list(self.counters)

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete state, hashable for cycle detection."""
        return (self.tick, self.counters, self.io.progress())

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Project the tick (it schedules the reads) and the counters."""
        return _WORKSPACE_MODEL.capture(
            tick=self.tick, counters=self.counters, input_cursor=self.io.progress()
        )

    def step(self) -> None:
        """Print this tick's reads, then advance the graph unless it was the last."""
        if self.halted:
            return
        while self.served < len(self.reads) and self.reads[self.served][0] == self.tick:
            value = self.counters[self.reads[self.served][1]]
            self.io.print_str(f"\n{value}" if self.served else str(value))
            self.served += 1
        if self.tick < self.last:
            self.counters = _advance(self.counters, self.edges)
        self.tick += 1


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once and allocate state per invocation."""
    source = require_text_source(source, options, "Thing of Shock")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Thing of Shock program through its last read."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Thing of Shock program through its last read."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
