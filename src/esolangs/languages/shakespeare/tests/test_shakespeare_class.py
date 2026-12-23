"""Two-counter machines in Shakespeare: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.shakespeare.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks, extra_steps

_CAST = ("Romeo", "Juliet")


def _roman(number: int) -> str:
    out = ""
    for value, digits in (
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    ):
        out += digits * (number // value)
        number %= value
    return out


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return one scene a state; Juliet is ``2^a 3^b``, and Romeo the digit printed."""
    primes = ("a fine joy", "the sum of a fine joy and a joy")

    def proceed(state: int) -> str:
        return f"et us proceed to scene {_roman(state + 2)}."

    def times(counter: int) -> str:
        return f"You are the product of yourself and {primes[counter]}. "

    lines = [
        "A Counting Play.",
        "Romeo, a voice.",
        "Juliet, a number.",
        "Act I: The Machine.",
        "Scene I: The Start.",
        "[Enter Romeo and Juliet]",
        "Romeo: You are a joy.",
        *(times(counter) * value for counter, value in enumerate(start)),
    ]
    for state, (op, arg, *to) in enumerate(machine):
        lines.append(f"Scene {_roman(state + 2)}: A State.")
        if op == "inc":
            lines.append(f"Romeo: {times(arg)}L{proceed(to[0])}")
        elif op == "dec":
            rest = f"the quotient between yourself and {primes[arg]}"
            lines.append(f"Romeo: Is the remainder of {rest} better than nothing?")
            lines.append(f"If so, l{proceed(to[1])}")
            lines.append(f"You are {rest}. L{proceed(to[0])}")
        else:
            digit = "a joy" if arg else "nothing"
            lines.append(f"Juliet: You are {digit}. Open your heart.")
            lines.append(f"L{proceed(to[0])}")
    lines.append(f"Scene {_roman(len(machine) + 2)}: The End.")
    return "\n".join([*lines, "[Exeunt]"])


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return one scene a state; Romeo and Juliet are the counters."""

    def proceed(state: int) -> str:
        return f"et us proceed to scene {_roman(state + 2)}."

    def add(counter: int, noun: str) -> str:
        return f"{_CAST[1 - counter]}: You are the sum of yourself and {noun}. "

    lines = [
        "A Counting Play.",
        "Romeo, a counter.",
        "Juliet, a counter.",
        "Hamlet, a digit.",
        "Act I: The Machine.",
        "Scene I: The Start.",
        "[Enter Romeo and Juliet]",
        *(add(counter, "a joy") * value for counter, value in enumerate(start)),
    ]
    for state, (op, arg, *to) in enumerate(machine):
        lines.append(f"Scene {_roman(state + 2)}: A State.")
        if op == "inc":
            lines.append(add(arg, "a joy") + "L" + proceed(to[0]))
        elif op == "dec":
            lines.append(
                f"{_CAST[arg]}: Am I better than nothing? If not, l{proceed(to[1])}"
            )
            lines.append(add(arg, "a pig") + "L" + proceed(to[0]))
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            noun = "a fine joy" if to[1] else "a joy"
            say = f"{_CAST[1 - arg]}: You are the sum of twice yourself and {noun}. "
            lines.append(say + "L" + proceed(to[0]))
        elif op == "pop":
            lines.append(
                f"{_CAST[arg]}: Am I better than nothing? If not, l{proceed(to[2])}"
            )
            odd = "the remainder of the quotient between yourself and a fine joy"
            half = "You are the quotient between yourself and a fine joy."
            lines.append(f"{add(arg, 'a pig')}Is {odd} better than nothing?")
            lines.append(f"If so, l{proceed(len(machine) + 1 + state)}")
            lines.append(f"{half} L{proceed(to[1])}")
        else:
            digit = "a joy" if arg else "nothing"
            lines.append("[Exit Romeo] [Enter Hamlet]")
            lines.append(f"Juliet: You are {digit}. Open your heart.")
            lines.append(f"[Exit Hamlet] [Enter Romeo] Juliet: L{proceed(to[0])}")
    end = len(lines)
    lines.append(f"Scene {_roman(len(machine) + 2)}: The End.")
    lines.append("[Exeunt]")
    halves = []
    for state, (op, arg, *to) in enumerate(machine):
        if op == "pop":
            halves.append(f"Scene {_roman(len(machine) + 3 + state)}: A Half.")
            halves.append(
                f"{_CAST[1 - arg]}: You are the quotient between yourself and a fine"
                f" joy. L{proceed(to[0])}"
            )
    lines[end:end] = halves
    return "\n".join(lines)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Shakespeare", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, native_runner(run))


def test_one_number_is_enough() -> None:
    check_compiler(compile_number, native_runner(run))


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Shakespeare")
    assert second == 2 * first
