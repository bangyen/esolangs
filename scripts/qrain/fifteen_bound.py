"""Verify the fifteen-input Qrain source maximum with integer certificates."""

import subprocess
from collections.abc import Iterable
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np  # type: ignore[import-not-found]
from scipy.optimize import linprog  # type: ignore[import-untyped]

from esolangs.languages.qrain.tests.test_five_size import _payload, _size

prices = [_size(3, value, 7, 7, None) for value in range(16)]
P = [8, *prices[1:15]]
base_edges = [(0, 0), *permutations(range(15), 2)]


def _bound(
    w: int,
    a: int,
    c: int,
    k: int,
    r: int,
    h: int = 1,
    other: int | None = None,
    second: tuple[int, int] | None = None,
) -> int:
    edges = base_edges + ([(other if other is not None else w, 0)] if a == 0 else [])
    degrees = np.array([[(i == x) + (j == x) for i, j in edges] for x in range(15)])
    cost = np.array([P[x] + P[y] for x, y in edges])
    # Other endpoint has cost >= 11 unless w, or >= 8 for a missing slot.
    i = w if other is None else other
    j = a
    sel = len(edges) - 1 if a == 0 else edges.index((i, j))
    caps = [4096 if 0 in e else r for e in edges]
    caps[sel] = r
    bounds = [
        (r if z == sel else 2 if e == second else 0, cap)
        for z, (e, cap) in enumerate(zip(edges, caps, strict=True))
    ]
    ordinary = [x for x in range(1, 15) if x != w]
    inequalities = list(degrees[ordinary])
    b = [c] * len(ordinary)
    fixed = (
        164072
        + c
        - (c - 1) * P[w]
        - (20 + (1 if i == w else P[i]) + P[a]) * (r - 1)
        + r
        + 3
    )
    if second is not None:
        fixed -= 36 + sum(1 if endpoint == w else P[endpoint] for endpoint in second)
    elif h > 1:
        fixed -= (53 if k < 2 or (a == 0 and k == r) else 50) * (h - 1) - h - 3
    for _ in range(100):
        z = linprog(
            -cost,
            A_ub=inequalities,
            b_ub=b,
            A_eq=[np.ones(len(edges)), degrees[0], degrees[w]],
            b_eq=[4096, k, c],
            bounds=bounds,
        )
        if not z.success:
            return 999999
        exact_scale = 1024
        eq = np.rint(-exact_scale * z.eqlin.marginals).astype(int)
        debt = np.maximum(0, np.rint(-exact_scale * z.ineqlin.marginals).astype(int))
        weights = (
            exact_scale * cost
            - eq @ np.array([np.ones(len(edges), dtype=int), degrees[0], degrees[w]])
            - debt @ np.array(inequalities, dtype=int)
        )
        certificate = (
            exact_scale * fixed
            + eq @ np.array([4096, k, c])
            + debt @ np.array(b)
            + sum(
                int(v) * (hi if v >= 0 else lo)
                for v, (lo, hi) in zip(weights, bounds, strict=True)
            )
        ) // exact_scale
        score = int(certificate)
        if score <= 428689:
            return score
        indices = sorted(
            (u for u, e in enumerate(edges) if 0 not in e or u == sel),
            key=lambda u: -z.x[u],
        )
        worst = 0
        for n in range(1, 66):
            g = indices[:n]
            high = [u for u in indices[n:] if z.x[u] > 2 * n * h]
            # sum(g) <= 2n(n-1) + 2n*len(high) + sum(other).
            rhs = 4096 + 2 * n * h * (n - 1) + 2 * n * h * len(high)
            excess = 2 * sum(z.x[g]) + sum(z.x[high]) - rhs
            if excess > worst + 1e-7:
                worst = excess
                group = g
                extra = high
                limit = rhs
        if worst < 1e-6:
            return score
        row = np.zeros(len(edges))
        row[group] = 2
        row[extra] = 1
        inequalities.append(row)
        b.append(limit)
    return score


type Profile = tuple[int, int, int, int, int, int]


def _check(profile: Profile, endpoints: Iterable[int], h: int, cap: int) -> None:
    upper, w, a, c, k, r = profile
    if upper <= cap:
        return
    for endpoint in endpoints:
        assert _bound(w, a, c, k, r, h, endpoint) <= 428689, (
            upper,
            w,
            a,
            c,
            k,
            r,
            h,
            endpoint,
        )


def verify() -> None:
    """Enumerate every profile above the witness and check its certificates."""
    slots = 8192
    fixed = 15 * 15 + 4 + 20 * slots
    assert fixed + _payload(slots, prices[1:15], 1) <= 428689
    for size in (2**i for i in range(1, 12)):
        for copies in range(2, slots // (2 * size) + 1):
            removed = (copies - 1) * size
            overhead = fixed - 20 * (copies - 1) * (size - 1) + copies + 3
            assert (
                overhead + _payload(slots - removed, prices[1:15], removed + 1)
                <= 428689
            )

    rows = []
    with TemporaryDirectory() as directory:
        binary = Path(directory) / "screen"
        source = Path(__file__).with_name("fifteen_screen.cpp")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", str(source), "-o", str(binary)], check=True
        )
        result = subprocess.check_output([str(binary)], text=True)
    for line in result.splitlines():
        values = tuple(map(int, line.split()))
        if len(values) == 2:
            assert values[1] <= 428689, values
        else:
            upper, w, a, c, k, r = values
            rows.append((upper, w, a, c, k, r))

    endpoints: Iterable[int]
    for profile in rows:
        upper, w, a, c, k, r = profile
        if upper <= 428689:
            continue
        if a:
            endpoints = (w,)
        else:
            assert k < 2 * r
            endpoints = range(1, 15)

        _check(profile, endpoints, 1, 428689)
        assert upper - (50 * 2 - 3 - 3) <= 428689 or upper > 428758
        if upper > 428758:
            for h in range(2, 6):
                _check(profile, endpoints, h, 428689 + 50 * (h - 1) - h - 3)
            assert upper - (50 * 5 - 6 - 3) <= 428689
        elif k:
            body = 53 if k == 1 or (a == 0 and k == r) else 50
            _check(profile, endpoints, 2, 428689 + body - 5)
        elif upper > 428737:
            assert upper - 79 <= 428689
            for second in base_edges:
                if 0 in second or second == (w, a):
                    continue
                saving = 36 + sum(
                    1 if endpoint == w else P[endpoint] for endpoint in second
                )
                if upper - saving > 428689:
                    assert _bound(w, a, c, k, r, 2, w, second) <= 428689, (
                        upper,
                        w,
                        a,
                        c,
                        r,
                        second,
                    )
    print("Verified", len(rows), "screened profiles")


if __name__ == "__main__":
    verify()
