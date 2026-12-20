"""Minsky Swap runs one-counter machines and no more: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

from esolangs.languages.minsky_swap.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso
from tests.support.stack_machine import (
    CounterState,
    random_counter_machine,
    run_counter_machine,
    run_machine,
)


def _halts(code: str) -> bool:
    """Decide a program, with each register in turn as the stack.

    A jump needs a 0 in the register, and only a jump repeats a command.  So a run
    that goes on forever has one register below the length of the code, again and
    again, and the pair of that register and the place repeats.
    """
    machine = _Machine(code, ScriptedIO(""))
    size = len(machine.prog)
    lassos = Lasso(), Lasso()
    while not machine.halted:
        registers = machine.reg
        if min(registers) >= size:
            return True
        for which, lasso in enumerate(lassos):
            height = registers[which]
            key = machine.ind, machine.ptr, registers[1 - which], height > 0
            if lasso.closes(key, height):
                return False
        machine.step()
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(3000):
        size = rng.randint(3, 10)
        code = "".join(rng.choices("+~*", (2, 2, 1), k=size))
        jumps = " ".join(str(rng.randint(1, size + 1)) for _ in range(code.count("~")))
        count[_halts(f"{code}\n{jumps}")] += 1
    assert min(count) > 100, count


def test_a_register_that_grows_forever_is_a_repeat() -> None:
    assert not _halts("*+*~\n1")


def compile_counter(states: list[CounterState], counter: int) -> str:
    """Return a program for ``states``, with the counter in the first register.

    The second register stays 0, so ``~`` there jumps and changes nothing.  Each
    state is four commands long and starts with the second register meant.
    """
    code = "+" * counter + "*"
    start = len(code) + 1
    end = start + 4 * len(states)
    jumps = []
    for state in states:
        if state[0] == "inc":
            code += "*+*~"
            jumps.append(start + 4 * state[1])
        else:
            code += "*~*~"
            # A 0 leaves the first register meant, so skip the target's "*".
            zero = start + 4 * state[2]
            jumps += [zero + (zero < end), start + 4 * state[1]]
    return f"{code}\n{' '.join(map(str, jumps))}"


def test_every_one_counter_machine_compiles() -> None:
    rng = random.Random(2)
    halted = caught = 0
    for _ in range(1500):
        states = random_counter_machine(rng, rng.randint(2, 7))
        counter = rng.randint(0, 12)
        expected = run_counter_machine(states, counter, 300)
        machine = _Machine(compile_counter(states, counter), ScriptedIO(""))
        end = run_machine(machine, 3000)
        if expected is None:
            assert end == "limit", (states, counter)
            continue
        assert (end, *machine.reg) == ("halt", expected, 0), (states, counter)
        halted += 1
        # Control: one more in the counter.
        caught += run_counter_machine(states, counter + 1, 300) != expected
    assert halted > 500
    assert caught > 200
