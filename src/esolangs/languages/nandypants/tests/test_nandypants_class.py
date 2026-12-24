"""Two-counter machines in Nandypants: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.nandypants.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import Machine, check_compiler
from tests.support.two_stacks import check_stacks, extra_steps


def _write(digit: int) -> str:
    """Append the digit's eight bits, lowest first."""
    return "".join("^\\^" if 48 + digit >> bit & 1 else "\\" for bit in range(8))


_TAPE = Tape("}", "{", "^", "^", "[", "]", _write)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which keeps a 1 under tape b's pointer."""
    code = ["v"]
    loops: list[int] = []
    count = 0
    for char in lower(machine, start, _TAPE):
        if char == "[":
            # The odd number jumps forward on a 0, the even one back on a 1.
            loops.append(count)
            code.append(f" {2 * count + 1} {2 * count} ")
            count += 1
        elif char == "]":
            loop = loops.pop()
            code.append(f" {2 * loop} {2 * loop + 1} ")
        else:
            code.append(char)
    return "".join(code)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with a stack on each tape and no loop along either.

    An item is a 1, its bit and a 1, and below the first is a 0, a 0 and a 1.  Both
    pointers rest on a stack's last 1, so a NAND flips the other tape's bit, and an even
    number always jumps back.  With that bit 0 an odd one always jumps forward.
    """
    assert start == (0, 0)
    # State i starts at label 2 i, and before it is the odd one for jumps from above.
    states = 2 * len(machine) + 2
    code = ["^v"]
    labels = states

    def go(state: int, here: int) -> str:
        return f" {2 * state} " if state <= here else f"^ {2 * state + 1} "

    for here, (op, arg, *to) in enumerate(machine):
        left, right, flip = ("{", "}", "^") if arg == 0 else ("<", ">", "v")
        # Falling into the first state has to look like a jump.
        code.append(f"{'' if here else '^'} {2 * here + 1} ^ {2 * here} ")
        if op == "out":
            byte = 48 + arg
            bits = ("\\" if byte >> bit & 1 else "^\\^" for bit in range(8))
            code.append("".join(bits) + go(to[0], here))
        elif op == "push":
            bit = flip if to[1] else ""
            code.append(f"{right}{flip}{right}{bit}{right}{flip}" + go(to[0], here))
        else:
            empty, zero = labels + 1, labels + 3
            labels += 4
            # A popped item leaves 0s.
            rest = f"{right}{flip}{left * 3}"
            code.append(
                f"{left * 2} {empty} {flip}{right} {zero} {flip}{rest}{go(to[0], here)}"
                f"{zero} {rest}{go(to[1], here)}{empty} {right * 2}{go(to[2], here)}"
            )
    code.append(f" {2 * len(machine) + 1} ")
    return "".join(code)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run)


def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Nandypants")
    assert second == 2 * first
