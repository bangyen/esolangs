"""Two-counter machines in Smu: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.smu.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: The counters, ``+`` for 1 each and a ``|`` at the end, and a lone ``+``.
_COUNTERS = ("++", "+++")
_ONE, _HEAD, _TAIL, _NONE = "=", "==", "===", "===="


#: What a 0 and a 1 put on a stack: a ``+``, and a ``+`` if it is a 1.
_BITS = ("=+|", "=++")


def _state(state: int) -> str:
    return "|" * (state + 1) + "="


def _branch(state: int, head: str = "") -> str:
    """Return the name of what a test goes on with, by the symbol it took."""
    return "=" + "|" * (state + 1) + "=" + head


def _push(*names: str) -> str:
    """Push the variables' values, joined."""
    first, second = (*names, _NONE)[:2]
    return f"({first})({second})+"


def _pop(name: str) -> str:
    return f"({name})="


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which first puts each state's code in a variable.

    A run starts with a string for the input on the stack, and ends by printing
    the top one and running the next.
    """
    halt = len(machine)
    drop = _pop(_HEAD)
    quiet = "()"
    codes = {_state(halt): drop, _ONE: "+"}
    codes |= dict(zip(_BITS, ("+|", "++"), strict=True))
    codes |= {
        name: "+" * value + "|" for name, value in zip(_COUNTERS, start, strict=True)
    }
    for state, (op, arg, *to) in enumerate(machine):
        goes = [_push(_state(target)) for target in to]
        counter = _COUNTERS[arg]
        if op == "out":
            # A character goes out low bit first.
            text = f"{48 + arg:08b}"[::-1].replace("0", "|").replace("1", "+")
            codes[_state(state)] = f"{drop}{goes[0]}({text})"
        elif op == "pop":
            first, second = _branch(state), "+" + "|" * (state + 1) + "="
            codes |= {first: first, second: second}
            for branch, taken, name in (
                (first, counter, _state(state)),
                (second, _TAIL, f"{first}+"),
            ):
                choose = f"{_push(branch, _HEAD)}({_NONE})+"
                take = f"{_push(taken)}|{_pop(_HEAD)}{_pop(_TAIL)}"
                codes[name] = drop + take + choose + quiet
            codes[f"{first}|"] = drop + goes[2] + quiet
            keep = _push(_TAIL) + _pop(counter)
            for head, go in zip("+|", goes, strict=False):
                codes[second + head] = drop + keep + go + quiet
        elif op in ("inc", "push"):
            one = _ONE if op == "inc" else _BITS[to[1]]
            add = _push(one, counter) + _pop(counter)
            codes[_state(state)] = drop + add + goes[0] + quiet
        else:
            branch = _branch(state)
            codes[branch] = branch
            # The name of the code to go on with ends in the symbol taken.
            choose = f"{_push(branch, _HEAD)}({_NONE})+"
            take = f"{_push(counter)}|{_pop(_HEAD)}{_pop(_TAIL)}"
            codes[_state(state)] = drop + take + choose + quiet
            codes[_branch(state, "|")] = drop + goes[1] + quiet
            keep = _push(_TAIL) + _pop(counter)
            codes[_branch(state, "+")] = drop + keep + goes[0] + quiet
    setup = "".join(f"({value}){_pop(name)}" for name, value in codes.items())
    return f"{setup}{drop}{_push(_state(0))}{quiet}"


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Smu", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Smu")
    assert second == 2 * first
