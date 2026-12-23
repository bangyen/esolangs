"""Two-counter machines in Piet: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from math import isqrt

import pytest

from esolangs.languages.piet.interpreter import run
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK, COLOURS, WHITE
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps, number

#: Each command as its steps in hue and lightness.
_STEPS = {
    "push": (0, 1),
    "pop": (0, 2),
    "+": (1, 0),
    "-": (1, 1),
    "*": (1, 2),
    "/": (2, 0),
    "%": (2, 1),
    "not": (2, 2),
    "pointer": (3, 1),
    "dup": (4, 0),
    "roll": (4, 1),
    "out": (5, 1),
}
_COLOURS = {steps: colour for colour, steps in COLOURS.items()}


class _Writer:
    """Commands in a row, and the names of the values on the stack."""

    def __init__(self) -> None:
        #: Each command, and the size of the block that it leaves.
        self.code: list[tuple[str, int]] = []
        self.names: list[str] = []

    def push(self, value: int) -> None:
        self.code.append(("push", value or 1))
        if not value:
            self.code.append(("not", 1))
        self.names.append("")

    def do(self, command: str, pops: int, name: str = "") -> None:
        """Run a command that replaces ``pops`` values by one."""
        self.code.append((command, 1))
        self.names[len(self.names) - pops :] = [name]

    def roll(self, depth: int, count: int) -> None:
        self.push(depth)
        self.push(count)
        self.code.append(("roll", 1))
        del self.names[-2:]
        top = self.names[-depth:]
        self.names[-depth:] = top[-count:] + top[:-count]

    def lift(self, name: str) -> int:
        """Bring a value to the top, and return how deep it was."""
        depth = len(self.names) - self.names.index(name)
        if depth > 1:
            self.roll(depth, depth - 1)
        return depth

    def get(self, name: str) -> None:
        """Push a copy of a value."""
        depth = self.lift(name)
        self.code.append(("dup", 1))
        self.names.append(name)
        self.roll(depth + 1, 1)
        self.names[-1] = ""

    def add(self, name: str, flag: str, value: int) -> None:
        """Add ``value`` to a value if the flag is 1."""
        if value:
            self.lift(name)
            self.get(flag)
            self.push(abs(value))
            self.do("*", 2)
            self.do("+" if value > 0 else "-", 2, name)

    def change(self, name: str, flag: str, command: str) -> None:
        """Add the top to a value, or take it off, if the flag is 1."""
        self.names[-1] = "change"
        self.get(flag)
        self.do("*", 2, "change")
        self.lift(name)
        self.lift("change")
        self.do(command, 2, name)

    def drop(self, name: str) -> None:
        self.lift(name)
        self.code.append(("pop", 1))
        self.names.pop()

    def match(self, state: int, name: str = "") -> None:
        """Push whether this is the state."""
        self.get("state")
        self.push(state)
        self.do("-", 2)
        self.do("not", 1, name)


def compile_machine(machine: Machine, start: tuple[int, int]) -> Raster:
    """Return the picture: the top row is one loop, and white leads back."""
    machine = machine[:-REPORTING]
    w = _Writer()
    for name, value in zip(("a", "b", "state"), (*start, 0), strict=True):
        w.push(value)
        w.names[-1] = name
    setup = len(w.code)
    for state, (op, arg, *to) in enumerate(machine):
        counter = "ab"[arg]
        w.match(state, "now")
        if op == "inc":
            w.add(counter, "now", 1)
            w.add("state", "now", to[0] - state)
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            w.get(counter)
            w.push(1 + to[1])
            w.do("+", 2)
            w.change(counter, "now", "+")
            w.add("state", "now", to[0] - state)
        elif op == "pop":
            w.get(counter)
            w.do("not", 1)
            w.do("not", 1)
            w.get("now")
            w.do("*", 2, "take")
            w.add(counter, "take", -1)
            w.get(counter)
            w.push(2)
            w.do("%", 2)
            w.get("take")
            w.do("*", 2, "bit")
            w.add("state", "now", to[2] - state)
            w.add("state", "take", to[1] - to[2])
            w.add("state", "bit", to[0] - to[1])
            w.drop("bit")
            w.get(counter)
            w.get(counter)
            w.push(2)
            w.do("/", 2)
            w.do("-", 2)
            w.change(counter, "take", "-")
            w.drop("take")
        else:
            # ``take`` is whether the counter is positive too.
            w.get(counter)
            w.do("not", 1)
            w.do("not", 1)
            w.get("now")
            w.do("*", 2, "take")
            w.add(counter, "take", -1)
            w.add("state", "now", to[1] - state)
            w.add("state", "take", to[0] - to[1])
            w.drop("take")
        w.drop("now")
    # The next round finds them in the order of this one.
    for name in ("a", "b", "state"):
        w.lift(name)
    # 1 + (a + b)^2 + a is dropped, or printed at the halt.
    w.get("a")
    w.get("b")
    w.do("+", 2, "sum")
    w.get("sum")
    w.do("*", 2)
    w.get("a")
    w.do("+", 2)
    w.push(1)
    w.do("+", 2)
    w.match(len(machine))
    w.code += [("pointer", 1), ("pop", 1)]
    return _picture(w, setup)


def compile_number(machine: Machine, start: tuple[int, int]) -> Raster:
    """Return the picture with one number, ``n = 2^a 3^b``, under the state.

    Every other value is pushed and taken off within a state's commands.
    """
    machine = machine[:-REPORTING]
    w = _Writer()
    w.push(1)
    for prime, value in zip((2, 3), start, strict=True):
        for _ in range(value):
            w.push(prime)
            w.do("*", 2)
    w.names[-1] = "n"
    w.push(0)
    w.names[-1] = "state"
    setup = len(w.code)
    for state, (op, arg, *to) in enumerate(machine):
        prime = 2 + arg
        w.match(state, "now")
        if op == "inc":
            # n + (p - 1) n where this is the state.
            w.get("n")
            w.push(prime - 1)
            w.do("*", 2)
            w.change("n", "now", "+")
            w.add("state", "now", to[0] - state)
        else:
            # ``take`` is whether p divides n too; n then loses (p - 1) n / p.
            w.get("n")
            w.push(prime)
            w.do("%", 2)
            w.do("not", 1)
            w.get("now")
            w.do("*", 2, "take")
            w.add("state", "now", to[1] - state)
            w.add("state", "take", to[0] - to[1])
            w.get("n")
            w.push(prime)
            w.do("/", 2)
            w.push(prime - 1)
            w.do("*", 2)
            w.change("n", "take", "-")
            w.drop("take")
        w.drop("now")
    for name in ("n", "state"):
        w.lift(name)
    # 1 + n is dropped, or printed at the halt.
    w.get("n")
    w.push(1)
    w.do("+", 2)
    w.match(len(machine))
    w.code += [("pointer", 1), ("pop", 1)]
    return _picture(w, setup)


def _picture(w: _Writer, setup: int) -> Raster:
    """Lay the commands out as a top row whose white leads back to ``setup``."""
    top: list[tuple[int, int, int]] = []
    colour = (0, 0)
    head = 0
    for nth, (command, size) in enumerate(w.code):
        if nth == setup:
            head = len(top)
        top += [_COLOURS[colour]] * size
        before = colour
        hue, light = _STEPS[command]
        colour = (colour[0] + hue) % 6, (colour[1] + light) % 3
    # The last block is three wide, so that the way down from it is clear of
    # the bar below the turn, which no way leads out of.
    turn, width = len(top) - 1, len(top) + 3
    top += [_COLOURS[colour]] * 3
    rows = [top, *([BLACK] * width for _ in range(4))]
    for row in range(1, 5):
        rows[row][head] = rows[row][width - 1] = WHITE
    rows[4][head:width] = [WHITE] * (width - head)
    out = (before[0] + 5) % 6, (before[1] + 1) % 3
    rows[1][turn] = _COLOURS[out]
    rows[2][turn - 1 : turn + 2] = [_COLOURS[out[0], (out[1] + 2) % 3]] * 3
    return Raster(tuple(map(tuple, rows)))


def _shown(first: int, second: int) -> int:
    """Return what the program prints at the halt."""
    return 1 + (first + second) ** 2 + first


def _run(program: Raster) -> str:
    """Return the counters as the simulator prints them."""
    value = int(native_runner(run)(program)) - 1
    both = isqrt(value)
    first = value - both * both
    return "1" * first + "0" + "1" * (both - first)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Piet", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        native_runner(run),
        count=15,
        final=lambda first, second: str(_shown(number(first), number(second))),
    )


def _run_number(program: Raster) -> str:
    """Return the counters from the printed ``1 + 2^a 3^b``."""
    value = int(native_runner(run)(program)) - 1
    counts = []
    for prime in (2, 3):
        count = 0
        while value % prime == 0:
            value //= prime
            count += 1
        counts.append(count)
    assert value == 1
    return "1" * counts[0] + "0" + "1" * counts[1]


@pytest.mark.medium
def test_one_number_is_enough() -> None:
    check_compiler(compile_number, _run_number)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Piet", final=True)
    assert second == 2 * first
