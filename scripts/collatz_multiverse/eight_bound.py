"""Replay the eight-input Collatz Multiverse character maximum."""

import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path

from esolangs.languages.collatz_multiverse.generator import _cm_chain

from .cell_bounds import _few_cells
from .seven_bound import _parameters, _small_routes

_MAXIMUM = 5238


def _prefixes(slots: int) -> Iterator[tuple[int, ...]]:
    # Only the four largest of fifteen positive counts affect either discount.
    for a in range((slots + 14) // 15, slots - 13):
        for b in range(1, min(a, slots - a - 13) + 1):
            for c in range(1, min(b, slots - a - b - 12) + 1):
                for d in range(1, min(c, slots - a - b - c - 11) + 1):
                    if slots - a - b - c - d <= 11 * d:
                        yield a, b, c, d


def _discounts(shape: tuple[int, ...]) -> tuple[int, ...]:
    # Removing any rank past the first three gives the same discount.
    discounts = []
    for top in range(4):
        a, b, c = (shape[:top] + shape[top + 1 :])[:3]
        discounts.append(14 * (a - 1) + b + c)
    return tuple(discounts)


def _savings(
    n: int,
    count: int,
    polarity: int,
    costs: dict[int, tuple[int, int]],
    *,
    transfer: bool,
) -> list[list[int]]:
    roots = {4 * j for j in range(1, count)} | {48 + polarity}
    if n >= 9:
        # Ignore any cell-array capture of address weight 64 for an upper bound.
        # Its build uses k31 and k2, so k31 may still need its own decoder capture.
        roots.add(31)
    if n == 10:
        roots.add(63)  # The additional address weight 128 needs 63 and 2.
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


def _polarity_limit(
    n: int, masks: list[int], p: int, costs: dict[int, tuple[int, int]]
) -> int:
    count = len(masks)
    heights = [(m ^ (15 * p)).bit_length() for m in masks]
    top = min(h for h in heights if h)
    loss = 0
    for transfer in (False, True):
        gains = _savings(n, count, p, costs, transfer=transfer)
        matrix = [
            [
                gains[code][m] if code < count - 1 or heights[j] == top else 100000
                for j, m in enumerate(masks)
            ]
            for code in range(count)
        ]
        loss = max(loss, _minimum_assignment(matrix))
    excess_bits = sum((m ^ (15 * p)).bit_count() for m in masks) - 2 * count
    return _few_cells(n, count, invert=bool(p)) + 13 * excess_bits - loss


def _fifteen(n: int, maximum: int, costs: dict[int, tuple[int, int]]) -> None:
    discounts = {_discounts(f)[:2] for f in _prefixes(1 << (n - 2))}
    for omitted in range(16):
        masks = [m for m in range(16) if m != omitted]
        limits = [_polarity_limit(n, masks, p, costs) for p in (0, 1)]
        # Opposite top masks are distinct. Skipping ranks 0 and 1 yields
        # the smallest possible pair of discounts, in either order.
        a, b = limits
        assert all(
            max(min(a - x, b - y), min(a - y, b - x)) <= maximum for x, y in discounts
        )


def _verify(n: int, maximum: int, previous: int, representatives: int) -> None:
    """Bound every route and assign all sixteen masks for the remaining shapes."""
    _small_routes(n, maximum)
    assert previous + len(f"w{n - 1}=z x+input,NOT PRINT.\n") < maximum
    base, *lines = _parameters(n).splitlines()
    rows = [list(map(int, line.split())) for line in lines]
    costs = {x: (build, capture) for x, _, _, build, capture in rows}
    _fifteen(n, maximum, costs)
    data = [[maximum, *map(int, base.split()[2:])], *[row[1:] for row in rows]]
    for p in (0, 1):
        data.extend(_savings(n, 16, p, costs, transfer=True))
    if n == 10:
        # At fixed ranks both raw prices increase equally. A decoder capture
        # of k63, or an array capture of k128, can only reduce the increase.
        delta = [
            _few_cells(n, 16, invert=p) - _few_cells(n - 1, 16, invert=p)
            for p in (False, True)
        ]
        assert delta[0] == delta[1]
        data.append(
            [
                previous + delta[0],
                *[_polarity_limit(n, list(range(16)), p, costs) for p in (0, 1)],
            ]
        )
    payload = "\n".join(" ".join(map(str, row)) for row in data)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "census"
        source = Path(__file__).with_name("rank_census.cpp")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", str(source), "-o", str(exe)], check=True
        )
        run = subprocess.run(
            [str(exe), str(n)],
            input=payload + "\n",
            capture_output=True,
            text=True,
            check=True,
        )
        assert int(run.stdout) == representatives


def verify() -> None:
    """Replay the eight-input bound."""
    _verify(8, _MAXIMUM, 4126, 16069)


if __name__ == "__main__":
    verify()
