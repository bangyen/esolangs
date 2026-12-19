"""Two-counter machines in queues: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.dragon_eater_67_loves_eating_children.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


class _Writer:
    """Emit commands on a queue of items, tracking which item is in front."""

    def __init__(self, items: int) -> None:
        self.out = ["!" * items]
        self.items = items
        self.front = 0

    def go(self, item: int) -> None:
        self.out.append("." * ((item - self.front) % self.items))
        self.front = item

    def push(self, item: int, times: int = 1) -> None:
        self.go(item)
        self.out.append("v" + "!" * times + "^")

    def pop(self, item: int) -> None:
        self.go(item)
        self.out.append("v,^")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which ends with the counters as the first two items."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    # The counters, a flag for each state, the halting one last, and a run flag.
    flags, running = 2, halt + 3
    w = _Writer(halt + 4)
    for counter, value in enumerate(start):
        w.push(counter, value)
    w.push(flags)
    w.push(running)
    w.out.append("[")
    for state in range(halt + 1):
        flag = flags + state
        w.go(flag)
        w.out.append("[")
        w.pop(flag)
        if state == halt:
            w.pop(running)
        else:
            op, arg, *to = machine[state]
            if op == "inc":
                w.push(arg)
                w.push(flags + to[0])
            else:
                w.push(flags + to[1])
                # Put a copy of the counter just after it, then run the loop's
                # body once if that is nonempty, by emptying it.
                copy = arg + 1
                w.go(arg)
                w.out.append(":")
                w.items, w.front = w.items + 1, copy + 1
                w.go(copy)
                w.out.append("[,!")
                w.front = copy + 1
                w.pop(arg)
                w.pop(flags + to[1] + 1)
                w.push(flags + to[0] + 1)
                w.go(copy)
                w.out.append("],")
                w.items, w.front = w.items - 1, copy
        w.go(flag)
        w.out.append("]")
    w.go(running)
    w.out.append("]")
    w.go(0)
    return "".join(w.out)


def _run(code: str) -> str:
    """Return the first two queues' lengths as the simulator prints them."""
    depth, sizes = 0, []
    for char in native_runner(run)(code):
        if char == "[":
            depth += 1
            if depth == 2:
                sizes.append(0)
            elif depth == 3:
                sizes[-1] += 1
        elif char == "]":
            depth -= 1
    return "1" * sizes[0] + "0" + "1" * sizes[1]


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("!dragon!eater!67!loves!eating!children!", compile_machine)
