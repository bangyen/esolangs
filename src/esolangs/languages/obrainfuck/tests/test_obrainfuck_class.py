"""Two-counter machines in oBrainfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.obrainfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_steps import lower
from tests.support.counter_machine import Machine, check_compiler, check_endless

#: In each block of cells: the machine's bit, a mark for a 0 just tested, the mark
#: of the block the head is in, and from here on a flag for each part.
_BIT, _ZERO, _HEAD, _FLAGS = range(4)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose brackets cross rather than nest."""
    steps = lower(machine, start)
    # A test has a second part, which runs on a 0.
    firsts = [0]
    for kind, _, _ in steps:
        firsts.append(firsts[-1] + 1 + (kind == "test"))
    parts = firsts[-1]
    width = _FLAGS + parts

    def go(old: int, new: int) -> str:
        return ">" * (new - old) + "<" * (old - new)

    def leave(at: int, to: int, part: int) -> str:
        """Set the next step's flag and jump from this part to the closers."""
        if to == len(steps):
            return f"{go(at, _HEAD)}-{go(_HEAD, _FLAGS + part)}["
        flag = _FLAGS + firsts[to]
        return f"{go(at, flag)}+{go(flag, _FLAGS + part)}["

    code = [f"{go(0, _HEAD)}+{go(_HEAD, _FLAGS)}+"]
    closers = []
    for step, (kind, arg, to) in enumerate(steps):
        part = firsts[step]
        here = _FLAGS + part
        code.append("[-")
        closers.append("]]")
        if kind == "move":
            code.append(f"{go(here, _HEAD)}-{go(0, arg * width)}+")
            code.append(leave(_HEAD, to, part))
        elif kind == "write":
            change = "+" if arg else "-"
            code.append(go(here, _BIT) + change + leave(_BIT, to, part))
        elif kind == "out":
            char = "+" * (48 + arg) + "." + "-" * (48 + arg)
            code.append(char + leave(here, to, part))
        else:
            # On a 0 the second bracket jumps, and the next part's closer sees
            # the mark instead of its flag.
            code.append(f"{go(here, _ZERO)}+<[>-{leave(_ZERO, arg, part)}")
            code.append(f"[-{leave(_ZERO, to, part + 1)}")
            closers[-1] += "]"
            closers.append("]]")
    again = go(_HEAD, _FLAGS) + ">".join(closers) + go(_FLAGS + parts - 1, _HEAD)
    return "".join(code) + f"[{again}]"


_run = native_runner(run)


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=30)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("oBrainfuck", compile_machine)
