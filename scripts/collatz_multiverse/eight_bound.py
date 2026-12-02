"""Replay the eight-input Collatz Multiverse character maximum."""

import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Iterator
from itertools import groupby
from pathlib import Path

from esolangs.languages.collatz_multiverse.generator import _cm_chain

from .cell_bounds import _few_cells
from .seven_bound import _parameters, _small_routes

_MAXIMUM = 5238


def _partitions(total: int, count: int, ceiling: int) -> Iterator[tuple[int, ...]]:
    if not count:
        if not total:
            yield ()
        return
    for first in range(
        (total + count - 1) // count, min(ceiling, total - count + 1) + 1
    ):
        for tail in _partitions(total - first, count - 1, first):
            yield (first, *tail)


def _discounts(shape: tuple[int, ...]) -> tuple[int, ...]:
    # Removing any rank past the first three gives the same discount.
    discounts = []
    for top in range(4):
        a, b, c = (shape[:top] + shape[top + 1 :])[:3]
        discounts.append(14 * (a - 1) + b + c)
    return tuple(discounts)


def _representatives() -> Iterator[tuple[int, ...]]:
    groups: dict[tuple[int, ...], list[tuple[tuple[int, ...], tuple[int, ...]]]] = (
        defaultdict(list)
    )
    for shape in _partitions(64, 16, 64):
        signature = tuple(sum(1 for _ in ties) for _, ties in groupby(shape))
        groups[signature].append((_discounts(shape), shape))
    # Identical tie groups allow identical assignments in both polarities.
    # A representative giving no larger discount for any top rank dominates.
    for cases in groups.values():
        frontier: list[tuple[int, ...]] = []
        for discounts, shape in sorted(cases):
            if any(
                all(a <= b for a, b in zip(old, discounts, strict=True))
                for old in frontier
            ):
                continue
            frontier.append(discounts)
            yield shape


def _savings(
    count: int, polarity: int, costs: dict[int, tuple[int, int]], *, transfer: bool
) -> list[list[int]]:
    roots = {4 * j for j in range(1, count)} | {48 + polarity}
    chain = _cm_chain(roots)
    saving = {x: costs[x][0] - costs[x][1] for x in chain}
    # A capture saves build minus capture even if the constant becomes dead.
    # Alternatively, a captured sole user removes its parent's entire build.
    # Only transfer to roots, so no charge is transferred twice.
    if transfer:
        for x in chain:
            users = [y for y, parents in chain.items() if x in parents]
            if x not in roots and len(users) == 1 and users[0] in roots:
                saving[x] = 0
                saving[users[0]] += costs[x][0]
    return [
        [
            sum(
                saving.get(4 + 4 * code + bit, 0)
                for bit in range(4)
                if not ((m ^ (15 * polarity)) >> bit) & 1
            )
            for m in range(16)
        ]
        for code in range(count)
    ]


def _minimum_assignment(matrix: list[list[int]]) -> int:
    # Each subset records the cheapest assignment of its masks to a prefix.
    full = (1 << len(matrix)) - 1
    least = [0] + [100000] * full
    for used in range(full):
        row = matrix[used.bit_count()]
        vacant = full ^ used
        while vacant:
            bit = vacant & -vacant
            child = used | bit
            least[child] = min(least[child], least[used] + row[bit.bit_length() - 1])
            vacant ^= bit
    return least[full]


def _fifteen(costs: dict[int, tuple[int, int]]) -> None:
    discounts = {_discounts(f)[:2] for f in _partitions(64, 15, 64)}
    for omitted in range(16):
        limits = []
        for p in (0, 1):
            masks = [m for m in range(16) if m != omitted]
            heights = [(m ^ (15 * p)).bit_length() for m in masks]
            top = min(h for h in heights if h)
            loss = 0
            for transfer in (False, True):
                gains = _savings(15, p, costs, transfer=transfer)
                matrix = [
                    [
                        gains[code][m] if code < 14 or heights[j] == top else 100000
                        for j, m in enumerate(masks)
                    ]
                    for code in range(15)
                ]
                loss = max(loss, _minimum_assignment(matrix))
            raw = (
                _few_cells(8, 15, invert=bool(p))
                + (2 - (omitted ^ (15 * p)).bit_count()) * 13
            )
            limits.append(raw - loss)
        # Opposite top masks are distinct. Skipping ranks 0 and 1 yields
        # the smallest possible pair of discounts, in either order.
        a, b = limits
        assert all(
            max(min(a - x, b - y), min(a - y, b - x)) <= _MAXIMUM for x, y in discounts
        )


def verify() -> None:
    """Bound every route and assign all sixteen masks for the remaining shapes."""
    _small_routes(8, _MAXIMUM)
    assert 4126 + len("w7=z x+input,NOT PRINT.\n") < _MAXIMUM
    base, *lines = _parameters(8).splitlines()
    rows = [list(map(int, line.split())) for line in lines]
    costs = {x: (build, capture) for x, _, _, build, capture in rows}
    _fifteen(costs)
    data = [[_MAXIMUM, *map(int, base.split()[2:])], *[row[1:] for row in rows]]
    for p in (0, 1):
        data.extend(_savings(16, p, costs, transfer=True))
    shapes = list(_representatives())
    data.append([len(shapes)])
    payload = "\n".join(" ".join(map(str, row)) for row in [*data, *shapes])
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "census"
        source = Path(__file__).with_name("eight_census.cpp")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", str(source), "-o", str(exe)], check=True
        )
        run = subprocess.run(
            [str(exe)], input=payload + "\n", capture_output=True, text=True, check=True
        )
        assert int(run.stdout) == len(shapes)


if __name__ == "__main__":
    verify()
