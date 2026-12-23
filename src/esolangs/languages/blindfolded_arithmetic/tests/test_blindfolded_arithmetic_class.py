"""Two-counter machines, by arithmetic alone: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from math import isqrt

from esolangs.languages.blindfolded_arithmetic.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    SPIN,
    Machine,
    check_compiler,
    check_endless,
    reporting,
)
from tests.support.two_stacks import check_stacks, number


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``i`` is 1, and ``e`` is the state."""
    machine = machine[:-REPORTING]
    # The program is run over and over, so the first pass sets up, in a
    # state of its own.
    halt, code = len(machine), []

    def here(state: int) -> None:
        """Set ``c`` to whether this is the state."""
        code.append("d = i - i")
        code.extend(["d = d + i"] * state)
        code.extend(["c = e - d", "c = c * c", "c = c + i", "c = i / c"])

    def move(old: int, new: int, when: str) -> None:
        """Add ``new - old`` to the state where ``when`` is 1."""
        code.extend([f"e = e {'+' if new > old else '-'} {when}"] * abs(new - old))

    here(0)
    for counter, value in zip("ab", start, strict=True):
        code += [f"{counter} = {counter} + c"] * value
    move(0, 1, "c")
    for state, (op, arg, *to) in enumerate(machine, 1):
        counter = "ab"[arg]
        here(state)
        if op == "inc":
            code.append(f"{counter} = {counter} + c")
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            code += [f"d = {counter} + i", *["d = d + i"] * to[1]]
            code += ["d = d * c", f"{counter} = {counter} + d"]
        elif op == "pop":
            code += [f"d = {counter} + i", "d = i / d", "d = d * c"]
            code += [f"{counter} = {counter} - c", f"{counter} = {counter} + d"]
            move(to[1], to[2], "d")
            move(state, to[1] + 1, "c")
            # ``d`` is the half, if this is the state, and ``c`` then the bit.
            code += ["d = i + i", f"d = {counter} / d", "d = d * c"]
            code += [f"{counter} = {counter} - d"] * 2
            code += [f"c = c * {counter}", f"{counter} = {counter} - c"]
            code.append(f"{counter} = {counter} + d")
            move(to[1], to[0], "c")
            continue
        else:
            # ``d`` is whether this is the state and the counter is 0.
            code += [f"d = {counter} + i", "d = i / d", "d = d * c"]
            code += [f"{counter} = {counter} - c", f"{counter} = {counter} + d"]
            move(to[0], to[1], "d")
        move(state, to[0] + 1, "c")
    # Print 1 + (a + b)^2 + a, by dividing by 0.
    here(halt + 1)
    code += ["d = a + b", "d = d * d", "d = d + a", "d = d * c"]
    code += ["c = i - c", "i = i + d", "d = d / c"]
    return "\n".join(code)


def _shown(first: int, second: int) -> int:
    """Return what the halting state prints."""
    return 1 + (first + second) ** 2 + first


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    value = int(native_runner(run)(code, "1")) - 1
    both = isqrt(value)
    first = value - both * both
    return "1" * first + "0" + "1" * (both - first)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Blindfolded Arithmetic", compile_machine, stdin="1")


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: native_runner(run)(code, "1"),
        final=lambda first, second: str(_shown(number(first), number(second))),
    )


def _rule(old: int, new: int) -> list[str]:
    """Return the lines that make ``i`` ``i * new / old`` where ``old`` divides it.

    ``a`` is the only other register, and lasts from no rule to the next.  With
    ``new`` 0 they halt there instead, with ``i * 2^k / old`` in ``i``.
    """
    power = max(old, new).bit_length()
    code: list[str] = []

    def constant(value: int) -> None:
        """Set ``a``: ``value`` times ``i``, by its bits, over ``i``."""
        code.append("a = i - i")
        for bit in f"{value:b}":
            code.extend(["a = a + a", *["a = a + i"] * int(bit)])
        code.append("a = a / i")

    def add(value: int) -> int:
        """Add ``value`` to ``a``; ``i`` doubles as often as is returned."""
        code.append("a = a * i")
        bits = f"{abs(value):b}"[::-1]
        for nth, bit in enumerate(bits):
            code.extend(["i = i + i"] * (nth > 0))
            code.extend([f"a = a {'+' if value > 0 else '-'} i"] * int(bit))
        code.extend(["a = a + a"] * (len(bits) - 1))
        code.append("a = a / i")
        return len(bits) - 1

    # ``i`` is now ``m = floor(2^power n / old)``, and ``a`` is ``m`` mod
    # ``2^power``, which is 0 iff ``old`` divides ``n``.
    code += ["i = i + i"] * power
    constant(old)
    code.append("i = i / a")
    constant(2**power)
    code += ["a = i / a", *["a = a + a"] * power, "a = i - a"]
    # Then ``a`` is whether it is not 0: ``(i + a - 1) / i``.
    add(-1)
    code += ["a = a + i", "a = a / i"]
    if not new:
        code.append("a = i / a")
        constant(old)
    else:
        # ``new`` if it was 0 and ``old`` if not, as ``(a + c)^2`` is
        # ``c^2 + (2c + 1) a``.
        odd, twos = old - new, 0
        while odd % 2 == 0:
            odd, twos = odd // 2, twos + 1
        half = (odd - 1) // 2
        power += add(half)
        code += ["a = a * a", *["a = a + a"] * twos]
        power += add(new - half * half * 2**twos)
    # The floor took off less than 1 in all, so round up.
    code.append("i = i * a")
    constant(2**power - 1)
    code.append("i = i + a")
    constant(2**power)
    code.append("i = i / a")
    return code


def compile_two(machine: Machine, start: tuple[int, int]) -> tuple[str, str]:
    """Return a program on ``a`` and ``i`` alone, and its input.

    ``i`` is ``3^x 5^y`` times a prime for the state.
    """
    machine = machine[:-REPORTING]
    size = len(machine)
    # State ``s`` has a second prime, for a decrement that stays in it.
    primes = [
        n
        for n in range(7, 40 * size + 40)
        if all(n % d for d in range(2, isqrt(n) + 1))
    ]
    again = primes[size + 1 :]
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        here, counter = primes[state], 3 + 2 * arg
        first, *other = (primes[min(j, size)] for j in to)
        if op == "inc":
            rules.append((here, first * counter))
            continue
        stays = first == here
        rules.append((here * counter, again[state] if stays else first))
        rules.append((here, other[0]))
        if stays:
            rules.append((again[state], here))
    code = [
        line for old, new in rules if old != new for line in _rule(old, new)
    ] + _rule(primes[size], 0)
    return "\n".join(code), str(3 ** start[0] * 5 ** start[1] * primes[0])


def _run_two(program: tuple[str, str]) -> str:
    """Return the counters from the printed ``2^k 3^x 5^y``."""
    code, stdin = program
    assert set(code) <= set("ai=+-*/ \n")
    value = int(native_runner(run)(code, stdin))
    counts = []
    for prime in (2, 3, 5):
        counts.append(0)
        while value % prime == 0:
            value //= prime
            counts[-1] += 1
    assert value == 1
    return "1" * counts[1] + "0" + "1" * counts[2]


def test_two_registers_are_enough() -> None:
    check_compiler(compile_two, _run_two)


def test_two_registers_run_forever_too() -> None:
    stdin = compile_two(reporting(SPIN), (2, 0))[1]
    check_endless(
        "Blindfolded Arithmetic",
        lambda machine, start: compile_two(machine, start)[0],
        stdin=stdin,
    )
