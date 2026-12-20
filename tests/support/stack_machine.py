"""Seeded machines on one stack or one counter: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any, Literal

from esolangs.runtime.io import ScriptedIO

#: ``push`` a symbol and go on; ``pop`` one, going on by it, or by the last
#: entry if the stack is empty; ``read`` a bit and go on by it; ``print`` a bit
#: and go on.  A state past the last one halts.
type StackState = (
    tuple[Literal["push", "print"], int, int]
    | tuple[Literal["pop", "read"], tuple[int, ...]]
)
#: ``inc`` and go on; ``dec``, going on at the first state, or if the counter is
#: 0 at the second.
type CounterState = tuple[Literal["inc"], int] | tuple[Literal["dec"], int, int]


def random_stack_machine(
    rng: random.Random, size: int, symbols: int
) -> list[StackState]:
    """Return ``size`` states over ``symbols`` stack symbols."""

    def go() -> int:
        return rng.randint(0, size)

    states: list[StackState] = []
    for _ in range(size):
        kind = rng.choices(("push", "pop", "read", "print"), (4, 4, 2, 2))[0]
        if kind == "push":
            states.append(("push", rng.randrange(symbols), go()))
        elif kind == "print":
            states.append(("print", rng.randrange(2), go()))
        elif kind == "pop":
            states.append(("pop", tuple(go() for _ in range(symbols + 1))))
        else:
            states.append(("read", (go(), go())))
    return states


def run_stack_machine(
    states: list[StackState], bits: str, limit: int
) -> tuple[str, str, int]:
    """Return how the run ends, what it printed and its greatest height.

    It ends by ``halt``, by ``eof`` at a read past the input, or at the ``limit``.
    """
    stack: list[int] = []
    at = used = peak = 0
    out = ""
    for _ in range(limit):
        if at >= len(states):
            return "halt", out, peak
        state = states[at]
        if state[0] == "push":
            stack.append(state[1])
            at = state[2]
            peak = max(peak, len(stack))
        elif state[0] == "print":
            out += str(state[1])
            at = state[2]
        elif state[0] == "pop":
            at = state[1][stack.pop() if stack else -1]
        elif used == len(bits):
            return "eof", out, peak
        else:
            at = state[1][int(bits[used])]
            used += 1
    return "limit", out, peak


def random_counter_machine(rng: random.Random, size: int) -> list[CounterState]:
    """Return ``size`` states of a one-counter machine."""
    return [
        ("inc", rng.randint(0, size))
        if rng.random() < 0.4
        else ("dec", rng.randint(0, size), rng.randint(0, size))
        for _ in range(size)
    ]


def run_counter_machine(
    states: list[CounterState], counter: int, limit: int
) -> int | None:
    """Return the counter at the halt, or None at the ``limit``."""
    at = 0
    for _ in range(limit):
        if at >= len(states):
            return counter
        state = states[at]
        if state[0] == "inc":
            counter, at = counter + 1, state[1]
        elif counter:
            counter, at = counter - 1, state[1]
        else:
            at = state[2]
    return None


def run_machine(machine: Any, limit: int) -> str:
    """Step an interpreter's machine and return how it ends, as above."""
    for _ in range(limit):
        if machine.halted:
            return "halt"
        try:
            machine.step()
        except EOFError:
            return "eof"
    return "limit"


def check_stack_compiler(
    compiler: Callable[[list[StackState], int], Any],
    load: Callable[[Any, ScriptedIO], Any],
    *,
    count: int = 300,
    budget: int = 60_000,
) -> None:
    """Require compiled machines to end and print as the simulator does.

    The control compiles each machine with the exits of its ``pop``s reversed.
    """
    rng = random.Random(1)
    ends = {"halt": 0, "eof": 0, "limit": 0}
    caught = tallest = 0
    for _ in range(count):
        symbols = rng.randint(1, 3)
        states = random_stack_machine(rng, rng.randint(2, 7), symbols)
        bits = "".join(rng.choices("01", k=rng.randint(0, 12)))
        end, out, peak = run_stack_machine(states, bits, 200)
        ends[end] += 1
        tallest = max(tallest, peak)

        def result(of: list[StackState]) -> tuple[str, str]:
            io = ScriptedIO(bits)  # noqa: B023 - called within this turn
            machine = load(compiler(of, symbols), io)  # noqa: B023
            return run_machine(machine, budget), io.getvalue()

        got, printed = result(states)
        assert got == end, (states, bits)
        # A run cut off has printed at least what 200 steps do.
        assert printed.startswith(out), (states, bits)
        if end != "limit":
            assert printed == out, (states, bits)
            swapped: list[StackState] = [
                ("pop", state[1][::-1]) if state[0] == "pop" else state
                for state in states
            ]
            caught += result(swapped) != (end, out)
    assert min(ends.values()) > count // 20, ends
    assert caught > count // 10
    assert tallest > 50
