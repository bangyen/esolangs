"""Two-counter and ring machines in EGL: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.egl.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.ring_machine import Ring, cases, endless


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return a one-row grid: a flag a state, then run, a, b, spare, test, 1 and 0."""
    size = len(machine)
    halt, spare, test, one, zero = size, size + 3, size + 4, size + 5, size + 6
    running = size + 7
    out, at = [f"{size + 8},1:"], 0

    def go(cell: int, text: str) -> None:
        nonlocal at
        out.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    go(0, "+")
    for counter, value in enumerate(start):
        go(size + 1 + counter, "+" * value)
    go(one, "+")
    go(running, "+(")
    for state, (op, arg, *to) in enumerate(machine):
        go(state, "(-")
        if op == "out":
            go(one if arg else zero, "=")
            go(to[0], "+")
        elif op == "inc":
            go(size + 1 + arg, "+")
            go(to[0], "+")
        else:
            counter = size + 1 + arg
            go(test, "+")
            go(to[1], "+")
            go(counter, "(-")
            go(spare, "+")
            go(counter, ")")
            go(spare, "(-")  # moves the counter back, less one the first time
            go(counter, "+")
            go(test, "(-")
            go(counter, "-")
            go(to[0], "+")
            go(to[1], "-")
            go(test, ")")
            go(spare, ")")
            go(test, "(-)")
        go(state, ")")
    go(halt, "(-")
    go(running, "-")
    go(halt, ")")
    go(running, ")")
    return "".join(out)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("EGL", compile_machine)


#: Offsets in a block of a ring: the loop's flag, used in the first one, the ring's
#: bit, a flag on the last one, and scratch.
_RUN, _BIT, _END, _PLAIN, _WRAP, _ZERO, _ONE = range(1, 8)


def compile_ring(ring: Ring, size: int) -> tuple[str, int]:
    """Return a one-row grid with a block for each bit, and a block's width.

    The head's block holds the state.  Only the declared width depends on ``size``.
    """
    halt = len(ring)
    old, new = _ONE + 1, _ONE + 1 + halt
    width = new + halt + 1
    out, at = [f"{width * size},1:"], 0

    def go(cell: int, text: str = "") -> None:
        nonlocal at
        out.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    def reflect() -> None:
        """Change between the last block and the first one."""
        nonlocal at
        out.append("|")
        at = width - at

    go(_RUN, "+")
    if halt:
        go(old, "+")
    else:
        go(_RUN, "-")
    reflect()
    go(_END, "+")
    reflect()
    go(_RUN, "(")
    for state, branches in enumerate(ring):
        go(old + state, "(-")
        go(_ZERO, "+")
        go(_BIT, "(-")
        go(_ZERO, "-")
        go(_ONE, "+")
        go(_BIT, ")")
        for flag, (write, to) in zip((_ZERO, _ONE), branches, strict=True):
            go(flag, "(-")
            go(_BIT, "+" * write)
            go(new + to, "+")
            go(flag, ")")
        go(old + state, ")")
    go(_PLAIN, "+")
    go(_END, "(-")
    go(_PLAIN, "-")
    go(_WRAP, "+")
    go(_END, ")")
    # Both loops below end on another block, where the second one's flag is 0.
    go(_PLAIN, "(-")
    for state in range(halt + 1):
        go(new + state, "(-")
        go(width + (old if state < halt else new) + state, "+")
        go(new + state, ")")
    go(width + _PLAIN, ")")
    at = _PLAIN
    go(_WRAP, "(-")
    go(_END, "+")
    for state in range(halt + 1):
        go(new + state, "(-")
        reflect()
        go(*((old + state, "+") if state < halt else (_RUN, "-")))
        reflect()
        go(new + state, ")")
    reflect()
    go(_WRAP, ")")
    go(_RUN, ")")
    return "".join(out), width


@pytest.mark.parametrize(("size", "least"), [(1, 3), (5, 10), (40, 60)])
def test_every_ring_machine_compiles(size: int, least: int) -> None:
    for ring, expected in cases(size, 20, least=least, cap=2000):
        code, width = compile_ring(ring, size)
        machine = _Machine(code, ScriptedIO())
        while not machine.halted:
            machine.step()
        cells = machine.memory
        assert cells[_BIT::width] == expected, ring
        # Nothing is left but the bits and the mark on the last block.
        assert sum(cells) == sum(expected) + 1


def test_a_long_ring_takes_a_short_program() -> None:
    ring = endless(5)
    lengths = [len(compile_ring(ring, size)[0]) for size in (1, 10**30)]
    assert lengths[1] <= lengths[0] + 30


def test_an_endless_ring_runs_on() -> None:
    machine = _Machine(compile_ring(endless(5), 5)[0], ScriptedIO())
    for _ in range(50_000):
        machine.step()
    assert not machine.halted
