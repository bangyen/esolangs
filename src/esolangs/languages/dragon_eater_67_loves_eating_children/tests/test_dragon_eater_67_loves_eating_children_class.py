"""Machines with two stacks in queues: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.dragon_eater_67_loves_eating_children.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import REPORTING, Machine, check_endless
from tests.support.two_stacks import as_stacks, check_stacks


class _Writer:
    """Emit commands on a queue of items, tracking which item is in front."""

    def __init__(self, items: int) -> None:
        self.out = ["!" * items]
        self.items = items
        self.front = 0

    def go(self, item: int) -> None:
        self.out.append("." * ((item - self.front) % self.items))
        self.front = item

    def set(self, flag: int, *, on: bool = True) -> None:
        self.go(flag)
        self.out.append("v!^" if on else "v,^")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which ends with the stacks as the first two items.

    A stack is an empty item and then its bits from the top: one empty queue for a 0
    and two for a 1.
    """
    machine = as_stacks(machine[:-REPORTING], start)
    halt = len(machine)
    # The stacks, a flag for each state, the halting one last, and a run flag.
    flags, running = 2, halt + 3
    w = _Writer(halt + 4)
    for item in (0, 1, flags, running):
        w.set(item)
    w.out.append("[")
    for state in range(halt + 1):
        w.go(flags + state)
        w.out.append("[")
        w.set(flags + state, on=False)
        if state == halt:
            w.set(running, on=False)
        else:
            op, arg, *to = machine[state]
            if op == "push":
                w.set(flags + to[0])
                w.go(arg)
                # The new item goes after the empty one, and only then gets its bit.
                w.out.append("v.![.]." + ("v!!^" if to[1] else "v!^") + "[.]^")
            else:
                one, zero, none = (flags + target for target in to)
                w.set(none)
                w.go(arg)
                w.out.append("v.[v,^^")
                w.set(none, on=False)
                w.set(zero)
                w.go(arg)
                w.out.append("v[v,^^")
                w.set(zero, on=False)
                w.set(one)
                w.go(arg)
                w.out.append("v],[.]]^")
        w.go(flags + state)
        w.out.append("]")
    w.go(running)
    w.out.append("]")
    w.go(0)
    return "".join(w.out)


def _run(code: str) -> str:
    """Return both stacks from the top, as a machine that reports them prints them."""
    shown = native_runner(run)(code).partition("\n")[0].removeprefix("Queue: ")
    items = eval(shown.replace("][", "],["))
    return "".join(str(len(bit) - 1) for stack in items[:2] for bit in stack[1:])


def test_compiled_machines_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run, final=lambda a, b: a[::-1] + b[::-1])


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("!dragon!eater!67!loves!eating!children!", compile_machine)
