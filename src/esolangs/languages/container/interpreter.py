"""Interpreter for Container.

Syntax and execution:
    Headers declare containers (``name=initial:`` or a bare ``name:``);
    following lines attach conditional deltas (``n cond``) to the
    most recent container.  Each tick updates every container from the *old*
    values; PRINT outputs OUT mod 128 (an ASCII character) when it turns on
    the empty-named container reads a character into IN when it fires, and
    EXIT halts.  ``run`` returns the EXIT code
    (``None`` if EXIT never fired) rather than exiting.

Input/output:
    A read at EOF supplies zero.

Errors:
    ProgramError: A rule before any declaration; a condition on an
    undeclared container (the page gives undeclared names no value); a
    negative initial value; ``<=`` against anything but a nonnegative
    decimal.

Decisions:
    * PRINT prints nothing while OUT is undeclared, as an undeclared
      container has no value; an empty program halts at once.
    * A number on the left of a condition is a constant, and ``>=`` also
      takes a negative constant.
    * A read into an undeclared IN is discarded, and a read replaces IN's
      computed value for that tick.
    * A later header of a name replaces the earlier one, value and rules.
    * Spaces are part of names, and a line holding ``:`` is a header.
    * A rule line is two words, an amount and a condition, as every example
      writes one; ``+0 A>= 2`` is rejected.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from esolangs.languages.container.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_split_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import parse_integer
from esolangs.runtime.source_hints import syntax_error

#: The container values, as an immutable name->value mapping in name order,
#: so one logical set of values has exactly one spelling.
type _Vars = tuple[tuple[str, int], ...]

#: One instant of a run: ``(vars, exit_code, tick, reads)`` -- the container
#: values, the EXIT code once it fires, the tick counter, and successful
#: input reads.  Each transition returns a new value rather than editing one
#: in place.
#:
#: ``exit_code`` is state because halting here is a value a tick produces,
#: not a position: EXIT changing is what stops the run, and the code it
#: changed to is what ``run`` returns.
#:
#: ``tick`` is deliberately excluded from ``snapshot``: it counts steps, not
#: state, and including it would make every state unique by construction
#: and reduce the cycle detector to a step budget.
type _State = tuple[_Vars, int | None, int, int]


def _get(variables: _Vars, name: str) -> int:
    """Return the value of container ``name``."""
    for key, value in variables:
        if key == name:
            return value
    # Unreachable from this module's call sites, and kept as the contract
    # rather than as a live path.  Every `_get` against the *old* variables
    # is guarded by a matching `_has`, and every `_get` against the *new*
    # ones is safe for a structural reason: `_tick` rebuilds its result from
    # `obj` -- one entry per declared container -- so a tick cannot drop a
    # name that was there before it.  Measured over a run of the input
    # example: zero key-set differences between a tick's input and output.
    raise KeyError(name)  # pragma: no cover - see above


def _has(variables: _Vars, name: str) -> bool:
    """Whether a container named ``name`` was declared."""
    return any(key == name for key, _ in variables)


def _tick(obj: list[Con], variables: _Vars) -> _Vars:
    """Return every container's value after one update, in name order."""
    old = dict(variables)
    return tuple(sorted((o.name, o.update(old)) for o in obj))


#: Whether a condition is ``<=``, then each side's text and its value as a
#: number, ``None`` if it is not one.
type _Condition = tuple[bool, str, int | None, str, int | None]


def _constant(text: str) -> int | None:
    try:
        return parse_integer(text)
    except ValueError:
        return None


@lru_cache(maxsize=1 << 12)  # reading them again each tick was 70% of a run
def _condition(text: str) -> _Condition:
    """Split ``A>=B`` or ``A<=B``; a name wins over a number when evaluated."""
    below = "<" in text
    x, y = text.split("<=" if below else ">=")
    return below, x, _constant(x), y, _constant(y)


class Con:
    """A named container whose rules add deltas to its value each tick."""

    def __init__(self, name: str) -> None:
        """Create a container with the given ``name`` and no rules."""
        self.name = name
        self.rules: list[tuple[int, str]] = []

    def add(self, cond: str) -> None:
        """Append a rule ``n cond`` that adds ``n`` when ``cond`` holds."""
        n, c = cond.split()
        # "Valid conditions are": A>=B, A>=constant, A<=constant.
        if "<=" in c and not c.split("<=")[1].isdecimal():
            raise syntax_error(
                f"'<=' compares with a constant only: {c}",
                "write the container comparison as B>=A",
            )
        self.rules.append((parse_integer(n), c))

    def update(self, var: dict[str, int]) -> int:
        """Return the value after applying every satisfied rule."""
        res = var[self.name]
        for n, c in self.rules:
            below, x, x_constant, y, y_constant = _condition(c)
            left, right = var.get(x, x_constant), var.get(y, y_constant)
            if left is None or right is None:
                # Neither a container nor a number: raises the reader's error.
                parse_integer(x if left is None else y)
                raise AssertionError("unreachable")
            b = left <= right if below else left >= right

            if b:
                res += n

        return max(res, 0)


type _Image = tuple[tuple[tuple[str, tuple[tuple[int, str], ...]], ...], _Vars]


def _parse(code: list[str]) -> tuple[list[Con], _Vars]:
    containers: list[Con] = []
    start: dict[str, int] = {}

    for raw in code:
        line = raw.strip()
        if ":" in line:
            line = line[:-1]
            if "=" in line:
                name, y = line.split("=")
                start[name] = parse_integer(y)
                if start[name] < 0:
                    raise ValueError("initial container value must be nonnegative")
            else:
                name = line
                start[name] = 0
            # A later header replaces the earlier one, rules too (Decisions):
            # kept, both rule sets ran every tick.
            containers = [c for c in containers if c.name != name]
            containers.append(Con(name))
        elif line:
            if not containers:
                raise syntax_error(
                    "rule line before any container declaration",
                    (
                        "declare a container ending in a colon before its "
                        "rules, for example name:"
                    ),
                )
            containers[-1].add(line)

    return containers, tuple(sorted(start.items()))


_WORKSPACE_MODEL = WorkspaceModel(
    "container-v1", ("variables", "exit_code", "input_cursor", "input_reads")
)


class _Machine:
    """Per-run Container state: the containers, their values, and EXIT."""

    eof_is_a_value = True

    def __init__(self, code: list[str] | _Image, io: IO) -> None:
        """Parse ``code`` into containers and start every value at rest."""
        self.io = io
        self._writer = _BufferedOutput()
        self._printed_tick = False
        if isinstance(code, list):
            self.obj, start = _parse(code)
        else:
            rules, start = code
            self.obj = []
            for name, entries in rules:
                container = Con(name)
                container.rules.extend(entries)
                self.obj.append(container)
        self.state: _State = (start, None, 0, 0)

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def var(self) -> dict[str, int]:
        """The container values, by name."""
        return dict(self.state[0])

    @property
    def exit_code(self) -> int | None:
        """The code EXIT halted with, or None while the run continues."""
        return self.state[1]

    @property
    def tick(self) -> int:
        """How many ticks have run."""
        return self.state[2]

    @property
    def halted(self) -> bool:
        """Whether EXIT has fired, or there was nothing to evaluate."""
        return self.state[1] is not None or not self.obj

    # The VM's language-shaped view: Named containers + tick count; ip the tick, memory
    # the values.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self.state[2]

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        # The values are kept in name order, so this is already sorted.
        return [value for _name, value in self.state[0]]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = 1 if self._printed_tick else self._writer.accepted
        exit_code = self.state[1]
        return _WORKSPACE_MODEL.capture(
            variables=frozenset(self.state[0]),
            exit_code=WorkspaceVariant("pending_output", (exit_code, accepted))
            if accepted
            else exit_code,
            input_cursor=self.io.progress(),
            input_reads=self.state[3],
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        variables, exit_code, _tick_count, reads = self.state
        # Successful reads distinguish unread input even when IO has no cursor.
        # EOF supplies zero without advancing it, so real EOF cycles stay detectable.
        boundary = (variables, exit_code, self.io.progress(), reads)
        accepted = 1 if self._printed_tick else self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one full tick, updating every container's value.

        :func:`_ports` decides the print and the read from the old/new
        comparison, :func:`_advance` decides EXIT.
        """
        if self.halted:
            return
        new = _tick(self.obj, self.state[0])
        output, reads = _ports(self.state[0], new)

        if output is not None and not self._printed_tick:
            char = chr(output)
            self._writer.write(self.io, char, first=lambda: self.io.print_char(char))
            self._printed_tick = True  # A subsequent read can fail in this tick.

        byte = None
        read_success = False
        if reads:
            # A pulse reads one character; EOF supplies the specified zero.
            try:
                byte = self.io.input_char()
            except EOFError:
                byte = 0
            else:
                read_success = True

        self.state = _advance(self.state, new, byte, read_success=read_success)
        if self._printed_tick:
            self._printed_tick = False


def _rises(variables: _Vars, new: _Vars, name: str) -> bool:
    """Whether ``name`` goes from zero to nonzero across a tick.

    EXIT instead fires on any *change*, so a program can exit with zero.
    """
    return (
        _has(variables, name) and _get(variables, name) == 0 and bool(_get(new, name))
    )


def _ports(variables: _Vars, new: _Vars) -> tuple[int | None, bool]:
    """Return what the tick wants done: a byte to print, and whether to read.

    ``PRINT`` prints OUT modulo 128, and only when OUT exists.
    """
    output = None
    if _rises(variables, new, "PRINT") and _has(variables, "OUT"):
        output = _get(new, "OUT") % (1 << 7)
    return output, _rises(variables, new, "")


# :func:`_advance` is a pure transition over an immutable ``_State`` with no ``io``
# argument.  The shell computes the tick, does the two effects that compare old
# against new values, and hands the read byte to the transition; :class:`_Machine`
# rebinds one state per ``step()``.
def _advance(
    state: _State,
    new: _Vars,
    byte: int | None,
    *,
    read_success: bool = False,
) -> _State:
    """Return the state a tick lands on.

    ``new`` is the computed tick, ``byte`` what the read took and writes
    into IN.  EXIT halts on a *change*, and the new value is the code.
    """
    variables, exit_code, count, reads = state
    if byte is not None:
        new = tuple(sorted({**dict(new), "IN": byte}.items()))
    if _has(variables, "EXIT") and _get(variables, "EXIT") != _get(new, "EXIT"):
        exit_code = _get(new, "EXIT")
    return (new, exit_code, count + 1, reads + int(read_success))


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed rules and give each invocation private containers."""
    source = require_split_source(source, options, "container")
    containers, start = _parse(source)
    image = (
        tuple((container.name, tuple(container.rules)) for container in containers),
        start,
    )
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: list[str] | _Image, io: IO) -> CompletionReport:
    """Return completion after the native machine halts."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO) -> int | None:
    """Run a Container program by ticking its rules until EXIT fires.

    Returns the EXIT code, or ``None``; EXIT is the normal halt.  Only the
    ``__main__`` block turns the code into a process exit.
    """
    machine = _Machine(code, io)
    drive(machine, policy=CAPABILITIES.completion)
    return machine.exit_code


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
