"""Shared witness builders and sparse-row scheduling."""

import random
from collections.abc import Callable
from typing import NamedTuple

import pytest

from checks.certification.fragments import section
from checks.certification.resource_evidence import PACKAGES, _provider
from esolangs.registry import LANGUAGES


def _seeded(n: int, seed: int) -> str:
    """A deterministic random table for the formula corpus."""
    width = 1 << n
    return f"{random.Random(7919 * seed + n).getrandbits(width):0{width}b}"


# language-owners: ["BFStack"]
def _bfstack_worst(n: int) -> str:
    """Keep one repeat in an alternating block beneath every wide one arm."""
    if n == 1:
        return "10"
    table = "11" + "01" * ((1 << (min(n, 8) - 1)) - 1)
    while len(table) < 1 << n:
        table = "1" * len(table) + table
    return table


def _morse(a: str, b: str, n: int) -> str:
    """Blocks ``a``, ``b`` in Thue-Morse order: halves both maximal, distinct."""
    for _ in range(n - 2):
        a, b = a + b, b + a
    return a


# language-owners: ["Caballo"]
def _caballo_chain(n: int) -> str:
    """The execution worst: every zero child holds a lone-1 dp chain.

    Row 0...0 skips one chain per level, 2 items a level; the tree is built
    on the complement, which has the fewer ones.
    """
    tree, size = "10", 2
    while size < 2**n:
        tree += "0" * (size - 1) + "1"
        size *= 2
    return "".join("10"[c == "1"] for c in tree) if n > 2 else tree


# language-owners: ["Dimensional"]
def _dimensional_worst(n: int) -> str:
    """Zero runs of 9 between single ones, one or two of 12 or 15 to fit.

    A counted run of l >= 9 costs 2l + e(l) against 2l, e(l)/(l+1) at most
    2/5 and only at l = 9; the base runs make T + 1 cells reach the knapsack's
    floor((2T+1)/5).
    """
    base = {0: [15], 1: [12], 2: [12] * 5, 3: [12, 15]}[n % 4]
    runs = base + [9] * ((2**n + 1 - sum(r + 1 for r in base)) // 10)
    table = "1".join("0" * r for r in runs)
    return table + "1" * (2**n - len(table))


# language-owners: ["Quassaunt"]
def _quassaunt_worst(n: int) -> str:
    """Height-k blocks pairing every value, so each level is full or all distinct."""
    k = 0
    while 1 << (k + 1) <= n - k - 1:
        k += 1
    size = 1 << (1 << k)
    blocks = []
    for j in range(1 << (n - k - 1)):
        c, a = divmod(2 * j, size)
        blocks += [a, (a + 1 + c) % size]
    return "".join(f"{v:0{1 << k}b}" for v in blocks)


# language-owners: ["Quassaunt"]
def _quassaunt_stack(n: int) -> str:
    """Equal halves, each ending in 0110: a chain's local, then the heaviest ``If``."""
    half = "0" * ((1 << n - 1) - 4) + "0110"
    return half + half


# language-owners: ["LaserFuck"]
def _laserfuck_worst(n: int) -> tuple[str, ...]:
    """The tree's: nodes all distinct, the all-ones row ending on a one.

    Past six, retain the single-positive and single-negative lookup controls.
    """
    width = 1 << n
    if n < 7:
        # Also the area's: parity ending on a one at row 0, every node distinct.
        return (
            "".join(str((row.bit_count() + n + 1) & 1) for row in range(width)),
            "".join(str(1 - row.bit_count() % 2) for row in range(width)),
        )
    return (
        "0" + "1" * (width - 1),
        "1" + "0" * (width - 1),
        "0" * (width - 1) + "1",
    )


# language-owners: ["FRACTRAN", "SendStuff", "Stisp"]
def _saturated(n: int, width: int, order: list[str]) -> str:
    """Width-``width`` subtables placed in ``order``, every one if they fit.

    Adjacent entries differ, so every shallower level is distinct too.
    """
    count, slots = len(order), (1 << n) // width
    if slots <= count:
        return "".join(order[:slots])
    return "".join(
        order[i % count] + order[(i + 1 + i // count) % count]
        for i in range(slots // 2)
    )


def _first_fit(n: int, distinct: Callable[[int], int]) -> int:
    """Width of the first depth's subtables whose ``distinct`` count fits."""
    depth = next(d for d in range(n) if distinct(1 << (n - d)) <= 1 << d)
    return 1 << (n - depth)


def _unequal_first(n: int) -> str:
    """Subtables with unequal halves first: the most diagram states."""
    s = _first_fit(n, lambda s: (1 << s) - (1 << (s // 2)))
    rows = [f"{k:0{s}b}" for k in range(1 << s)]
    return _saturated(n, s, sorted(rows, key=lambda y: y[: s // 2] == y[s // 2 :]))


# language-owners: ["Eval", "Fish", "Sonata"]
def _low_one(n: int) -> str:
    """One-hot at row T - 2: every input essential, no symmetry."""
    return "0" * ((1 << n) - 2) + "10"


# language-owners: ["1 + i"]
def _one_i_swapped(m: int) -> str:
    """The largest m-input table, the workspace worst: swap halves, double."""
    table = "0010"
    while len(table) < 1 << m:
        half = len(table) // 2
        table = table[half:] + table[:half] + table
    return table


def band_marks(band: str | None, case: str) -> list[pytest.MarkDecorator]:
    """Marks for a band; a weekly case names what it alone checks."""
    if band is None:
        return []
    if band == "weekly":
        return [pytest.mark.weekly, pytest.mark.cost_evidence(f"ledger: {case}")]
    return [getattr(pytest.mark, band)]


class SparseRows(NamedTuple):
    """Named rows of one truth table, including its construction witness."""

    table: str
    rows: tuple[int, ...]
    witness: int


class SparseRegistration(NamedTuple):
    """Language-owned sparse witnesses and run bands."""

    build: Callable[[int], SparseRows | tuple[SparseRows, ...]]
    arities: tuple[int, ...]
    bands: dict[int, str]


def sparse_registrations() -> dict[str, SparseRegistration]:
    """Load and validate sparse witness declarations for the proof suites."""
    found = {}
    for name, language in LANGUAGES.items():
        path = PACKAGES / language.id / "language.toml"
        row = (section(path, "resource_evidence") or {}).get("sparse")
        if row is None:
            continue
        if not isinstance(row, dict) or set(row) != {
            "provider",
            "arities",
            "bands",
        }:
            raise ValueError(f"{path}: invalid sparse witness declaration")
        arities = row["arities"]
        bands = row["bands"]
        if (
            not isinstance(arities, list)
            or not arities
            or any(type(arity) is not int or arity < 1 for arity in arities)
            or len(arities) != len(set(arities))
            or not isinstance(bands, dict)
            or set(bands) != {str(arity) for arity in arities}
            or any(band not in ("medium", "slow", "weekly") for band in bands.values())
        ):
            raise ValueError(f"{path}: invalid sparse witness scope")
        found[name] = SparseRegistration(
            _provider(name, row["provider"]),
            tuple(arities),
            {int(arity): band for arity, band in bands.items()},
        )
    return found
