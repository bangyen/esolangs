"""Circuits of AND and OR, whose value is hard to find: docs/proofs/halting-cost.md.

The first two signals are 0 and 1.  Each gate takes two earlier ones and gives the
next.  The last one is the circuit's value.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any, Literal

from esolangs.runtime.io import ScriptedIO
from tests.support.stack_machine import StackState, run_machine

type Circuit = list[tuple[Literal["and", "or"], int, int]]


def random_circuit(rng: random.Random, size: int) -> Circuit:
    """Return ``size`` gates, of which the last takes the two before it."""
    gates: Circuit = [
        (rng.choice(("and", "or")), rng.randrange(at), rng.randrange(at))
        for at in range(2, size + 1)
    ]
    return [*gates, (rng.choice(("and", "or")), size - 1, size)]


def value(circuit: Circuit) -> int:
    """Return the last signal."""
    signals = [0, 1]
    for kind, one, other in circuit:
        signals.append(
            signals[one] & signals[other]
            if kind == "and"
            else signals[one] | signals[other]
        )
    return signals[-1]


def stack_machine(circuit: Circuit) -> tuple[list[StackState], int]:
    """Return a machine that halts iff the value is 0, and its number of symbols.

    It asks for a gate's first signal with the gate on the stack.  The answer either
    is the gate's too, or the second signal is.
    """
    count = len(circuit)
    halt, loop = count + 3, count + 2
    answer = [count, count + 1]

    def ask(signal: int) -> int:
        return answer[signal] if signal < 2 else signal - 2

    states: list[StackState] = [
        ("push", gate, ask(one)) for gate, (_, one, _) in enumerate(circuit)
    ]
    for bit, end in enumerate((halt, loop)):
        settles = "or" if bit else "and"
        targets = [
            answer[bit] if kind == settles else ask(other) for kind, _, other in circuit
        ]
        states.append(("pop", (*targets, end)))
    states.append(("push", 0, loop))
    return _start_at(states, ask(count + 1)), count


def _start_at(states: list[StackState], first: int) -> list[StackState]:
    """Exchange the first state with another one."""

    def to(state: int) -> int:
        return {0: first, first: 0}.get(state, state)

    moved: list[StackState] = []
    for at in range(len(states)):
        state = states[to(at)]
        if state[0] == "push" or state[0] == "print":
            moved.append((state[0], state[1], to(state[2])))
        else:
            moved.append((state[0], tuple(map(to, state[1]))))
    return moved


def check_stack_circuits(
    compiler: Callable[[list[StackState], int], Any],
    load: Callable[[Any, ScriptedIO], Any],
) -> None:
    """Require compiled machines to halt iff their circuit's value is 0."""
    rng = random.Random(3)
    count = [0, 0]
    for _ in range(60):
        circuit = random_circuit(rng, rng.randint(2, 6))
        machine = load(compiler(*stack_machine(circuit)), ScriptedIO(""))
        ends = run_machine(machine, 20_000)
        assert ends == ("limit" if value(circuit) else "halt"), circuit
        count[value(circuit)] += 1
    assert min(count) > 10, count
