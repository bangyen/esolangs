"""Compare the shipped FRACTRAN generator with a row-addressed tree."""

from __future__ import annotations

import random

from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.helpers import constant_span_test
from esolangs.languages.fractran.descriptor import PAIR
from esolangs.languages.fractran.generator import _primes, _tree, fractran
from esolangs.languages.fractran.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import row_bits

# Every row of a random table to n=9: the direct route's rows run ~2.5e5 steps
# from n=7, 636 s at load ~24 (2026-12-28), so the proof left ``ci``.
BAND = "by-hand"
COST = 636.0


def row_addressed(truth_table: str) -> str:
    """Return the tree this generator used to be: one prime a row."""
    n = len(truth_table).bit_length() - 1
    constant = constant_span_test(truth_table)
    nodes: list[tuple[int, int, int]] = []

    def walk(depth: int, lo: int, hi: int) -> int:
        if depth == n or constant(lo, hi):
            nodes.append((-1, int(truth_table[lo]), 0))
        else:
            mid = (lo + hi) // 2
            zero = walk(depth + 1, lo, mid)
            nodes.append((depth, zero, walk(depth + 1, mid, hi)))
        return len(nodes) - 1

    walk(0, 0, len(truth_table))
    primes = _primes(1 + n + len(nodes))
    inputs, states = primes[1 : 1 + n], primes[1 + n :]
    fractions = []
    for index, (depth, first, second) in enumerate(nodes):
        if depth < 0:
            fractions.append(f"{2 if first else 1}/{states[index]}")
            continue
        fractions.append(f"{states[second]}/{states[index] * inputs[depth]}")
        fractions.append(f"{states[first]}/{states[index]}")
    fractions += [f"1/{prime}" for prime in inputs]
    start = "*".join(
        [str(states[-1])] + [f"{prime}^{TEMPLATE_CHAR}" for prime in inputs]
    )
    return " ".join([start, *fractions])


def run(code: str) -> tuple[int, int]:
    """Return the value printed on halting and the fractions applied.

    On the shipped machine: testing each fraction by division took 1.4 s a row at
    n=9, where the worst takes thousands of steps, and this 0.01 s.
    """
    io = ScriptedIO("")
    machine = _Machine(code, io)
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    return int(io.getvalue()), steps - 1


def rows(template: str, truth_table: str) -> int:
    """Run every row; return the worst step count."""
    n = len(truth_table).bit_length() - 1
    worst = 0
    for row in range(len(truth_table)):
        bits = row_bits(row, n)
        code = fill_runs(template, TEMPLATE_CHAR, [PAIR] * n, bits)
        value, steps = run(code)
        want = 2 if truth_table[row] == "1" else 1
        assert value == want, (truth_table[:16], row, value, want)
        worst = max(worst, steps)
    return worst


def spelled(template: str) -> set[int]:
    """The primes the text names -- the set the address budget prices."""
    primes: set[int] = set()
    for token in template.split():
        for side in token.split("/"):
            for factor in side.split("*"):
                base, p = int(factor.split("^")[0]), 2
                while p * p <= base:
                    while base % p == 0:
                        primes.add(p)
                        base //= p
                    p += 1
                if base > 1:
                    primes.add(base)
    return primes


def cap(n: int) -> int:
    """Distinct subtables a depth can hold, summed: ``O(T / log T)`` states."""
    return sum(min(1 << d, 1 << (1 << (n - d))) for d in range(n + 1))


def _tables(n: int) -> list[str]:
    """One random table, and the shapes a random one never covers."""
    half = 1 << (n - 1) if n else 1
    return [
        "".join(random.choice("01") for _ in range(1 << n)),
        "0" * (1 << n),
        "1" * (1 << n),
        "".join(str((row).bit_count() & 1) for row in range(1 << n)),
        "0" * half + "1" * ((1 << n) - half),
    ]


def _check_rows(failures: list[str]) -> int:
    """Every row of every table, against both constructions."""
    checked = 0
    for n in range(1, 10):
        worst = 0
        for table in _tables(n):
            try:
                steps = rows(fractran(table), table)
                tree_steps = rows(row_addressed(table), table)
            except AssertionError as error:
                failures.append(f"n={n} answered wrongly: {error}")
                continue
            checked += 2 << n
            worst = max(worst, steps)
            if tree_steps > 2 * n + 1:
                failures.append(f"n={n} tree ran {tree_steps} > 2n+1 steps")
        print(f"  n={n:>2} rows={5 << n:>5} ok  steps<={worst:>3}")
    return checked


def _check_sizes(failures: list[str]) -> None:
    """Characters an entry: falling for the diagram, climbing for the tree."""
    print(
        f"\n  {'n':>3} {'T':>6} {'shared':>8} {'/T':>6} {'tree':>8} {'/T':>6} "
        f"{'states':>7} {'cap':>7}"
    )
    worst = 0.0
    for n in range(4, 15):
        table = "".join(random.choice("01") for _ in range(1 << n))
        template, tree_text = fractran(table), row_addressed(table)
        size, tree = len(template), len(tree_text)
        states = len(_tree(table, n))
        if states > cap(n):
            failures.append(f"n={n} built {states} states over the cap {cap(n)}")
        if n >= 8:
            worst = max(worst, size / (1 << n))
            if tree <= size:
                failures.append(f"n={n} the row-addressed tree was not beaten")
        print(
            f"  {n:>3} {1 << n:>6} {size:>8} {size / (1 << n):>6.2f} "
            f"{tree:>8} {tree / (1 << n):>6.2f} {states:>7} {cap(n):>7}"
        )
    if worst > 8.0:
        failures.append(f"shared size reached {worst:.2f} characters an entry")


def main() -> int:
    random.seed(20260927)
    failures: list[str] = []
    checked = _check_rows(failures)
    _check_sizes(failures)
    print(f"\n  rows executed against their table   : {checked}")
    if failures:
        for line in failures:
            print(f"  FAIL: {line}")
        return 1
    print("  generated sources fit the size controls and answered every tested row")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
