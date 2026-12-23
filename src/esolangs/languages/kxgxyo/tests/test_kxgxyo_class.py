"""Two-counter machines in kxgxyo: docs/proofs/turing-completeness.md#kxgxyo.

Numbers modulo a prime are enough: docs/proofs/efficiency.md#kxgxyo.
"""

from __future__ import annotations

import random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.kxgxyo.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_endless,
    check_short,
    check_two_numbers,
)

#: Code on the stack below the state's number, and the states it may go to:
#: one, or two by whether the top is nonzero.
type State = tuple[str, tuple[str, ...]]


def _add(value: int) -> str:
    return f"k {value} x " if value else ""


def _times(factor: int) -> str:
    return "g " * (factor - 1) + "x " * (factor - 1)


def assemble(states: dict[str, State], first: str, data: int) -> str:
    """Return the loop that runs ``states``; a name not in them halts."""
    number = {name: i for i, name in enumerate(states, 1)}

    def go(name: str) -> int:
        return number.get(name, 0)

    cases = []
    for name, (code, to) in states.items():
        leave = f"k {go(to[0])} "
        if len(to) == 2:
            leave = f"g z o {leave}k 1 k 0 r x k -1 x z o k 0 k {go(to[1])} k 0 r o "
        i = number[name]
        cases.append(f"g k {-i} x z o k 0 k 0 r x z o {code}{leave}k 0 r o ")
    return f"k {data} k {go(first)} z {''.join(cases)}r o"


def remainder(
    states: dict[str, State], name: str, base: int, sign: int, to: list[str]
) -> None:
    """Add states that go to ``to[|v| % base]``, for a top ``v`` of sign ``sign``."""
    states[name] = "g ", (f"{name}.0",)
    for r in range(base):
        states[f"{name}.{r}"] = "", (f"{name}.{r}-", f"{name}.{r}=")
        states[f"{name}.{r}-"] = _add(-sign), (f"{name}.{(r + 1) % base}",)
        states[f"{name}.{r}="] = "o ", (to[r],)


def divide(states: dict[str, State], name: str, by: int, sign: int, then: str) -> None:
    """Add states from ``N``, a multiple of ``by`` of sign ``sign``, to ``-N/by``."""
    m = max(by, 2)
    states[name] = _times(m // by) + "g " + _add(sign), (f"{name}.list",)
    states[f"{name}.list"] = _add(-sign), (f"{name}.more", f"{name}.end")
    states[f"{name}.more"] = _add(sign) + "g " + _add(-sign * m), (f"{name}.list",)
    states[f"{name}.end"] = _add(-sign), (f"{name}.read0",)
    for s in range(m):
        # The sum is -sign * (j + 1) at item j = s mod m, unless the list is over.
        following = [f"{name}.over"] * m
        following[(s + 1) % m] = f"{name}.next{s}"
        remainder(states, f"{name}.read{s}", m, -sign, following)
        states[f"{name}.next{s}"] = (
            _times(m + 1) + _add(-2 * sign) + "x ",
            (f"{name}.read{(s + 1) % m}",),
        )
    states[f"{name}.over"] = _add(sign * (m + 3)), (then,)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the stack is ``2^a 3^b`` and a state's number."""
    states: dict[str, State] = {}
    for i, (op, arg, *to) in enumerate(machine):
        name, after = f"{i}", [str(j) for j in to]
        if op == "out":
            states[name] = f"k {48 + arg} y ", (after[0],)
        elif op == "inc":
            states[name] = _times(2 + arg), (after[0],)
        else:
            by = 2 + arg
            remainder(states, name, by, 1, [f"{name}/", *[after[1]] * (by - 1)])
            divide(states, f"{name}/", by, 1, f"{name}~")
            divide(states, f"{name}~", 1, -1, after[0])
    return assemble(states, "0", 2 ** start[0] * 3 ** start[1])


_run = native_runner(run)


def _final(code: str) -> list[int]:
    machine = _Machine(code, ScriptedIO(""))
    while not machine.halted:
        machine.step()
    return machine.stack


@pytest.mark.parametrize("by", [1, 2, 3])
@pytest.mark.parametrize("sign", [1, -1])
def test_one_number_is_divided_exactly(by: int, sign: int) -> None:
    states: dict[str, State] = {}
    divide(states, "start", by, sign, "halt")
    for quotient in range(1, 25):
        # The 7 below must stay, and must not be read.
        code = "k 7 " + assemble(states, "start", sign * by * quotient)
        assert _final(code) == [7, -sign * quotient]


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=12)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("kxgxyo", compile_machine)


#: A random prime of 128 bits.
_PRIME = 331986716167800290115520046568143566753


def _path(code: str, steps: int, prime: int = 0) -> list[int]:
    """Return the places of a run, whose numbers are kept modulo ``prime`` if given."""
    machine = _Machine(code, ScriptedIO(""))
    places = []
    for _ in range(steps):
        if machine.halted:
            break
        at, stack, depth = machine._core
        places.append(at)
        if prime and stack:
            machine._core = at, (stack[0] % prime, stack[1]), depth
        try:
            machine.step()
        except HaltError:
            break
    return places


@pytest.mark.medium
def test_a_run_modulo_a_prime_is_the_same() -> None:
    """Random loops whose numbers grow to hundreds of bits.

    The controls are a small prime, and a large one that is not random: modulo
    ``2^61 - 1`` doubling comes back after 61 times.
    """
    rng = random.Random(0)
    small = cyclic = large = 0
    for _ in range(400):
        words = rng.choices(["k 1", "k -1", "k 2", "k -3", "g", "g x", "x"], k=14)
        for at in sorted(rng.sample(range(15), 4), reverse=True):
            words.insert(at, "")
        for word, at in zip(
            ("z", "z", "r", "r"),
            [at for at, word in enumerate(words) if not word],
            strict=True,
        ):
            words[at] = word
        code = "k 1 k 1 k 1 " + " ".join(words)
        places = _path(code, 2000)
        assert _path(code, 2000, _PRIME) == places, code
        small += _path(code, 2000, 5) != places
        cyclic += _path(code, 2000, 2**61 - 1) != places
        machine = _Machine(code, ScriptedIO(""))
        for _ in places[1:]:
            machine.step()
        large += max(map(abs, machine.stack), default=0) > 2**100
    assert small > 20
    assert cyclic
    assert large > 20


class _Values(_Machine):
    @property
    def memory(self) -> list[int]:
        """The stack."""
        return self.stack


def _load(code: str) -> _Values:
    return _Values(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    """A division keeps ``N`` and its quotient, and copies of ``N``.

    Dividing takes ``N`` steps, so the counters start at 12 and 14.  The
    states' numbers reach the hundreds, below the bound.
    """
    check_two_numbers(compile_machine, _load, starts=(12, 14), doublings=0, bound=1000)
    # The probe fires: a division has both numbers above the bound.
    program = _load(compile_machine([("dec", 0, 1, 1)], (12, 0)))
    for _ in range(20_000):
        program.step()
        if len({abs(v) for v in program.stack if abs(v) > 1000}) == 2:
            break
    else:
        raise AssertionError(program.stack)
