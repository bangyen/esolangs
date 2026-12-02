"""Replay the full-support and common-top maxima above ten inputs."""

import subprocess
import tempfile
from pathlib import Path

from esolangs.languages.collatz_multiverse.generator import _CM_PAD, _cm_build
from esolangs.languages.collatz_multiverse.tests.formulas import (
    scaling_terms,
    size_witness,
)

from .cell_bounds import _few_cells
from .eight_bound import _polarity_limit
from .seven_bound import _parameters


def _fixed(n: int) -> int:
    return scaling_terms(n, "")["F"]


def _check_routes(n: int, limit: int, fifteen: int) -> None:
    slots = 1 << (n - 2)
    # From ten inputs on, extra powers and their Mersenne parents extend the
    # existing 128 -> 63 chain above the decoder. Each envelope increases by
    # exactly 33 per extra cell plus the change in the fixed source cost.
    delta = 33 * (slots - 256) + _fixed(n) - _fixed(10)
    for k in range(1, 17):
        prices = [_few_cells(n, k, invert=p) for p in (False, True)]
        assert all(
            price == _few_cells(10, k, invert=bool(p)) + delta
            for p, price in enumerate(prices)
        )
        if k <= 3:
            assert sum(prices) // 2 <= limit
        elif k < 16:
            # For distinct top masks the two discounts sum to at least
            # 14(f0+f1-2)+2(f2+f3) >= 32*S/k-28 (descending counts).
            # Each mask also supplies one even decoder entry across polarities;
            # only the final codes can miss the directly needed weight.
            raw = sum(prices) - 33 * (k - 2) if k != 15 else fifteen + 2 * delta
            assert (raw - (32 * slots + k - 1) // k + 28) // 2 <= limit
    # A common top below 8 excludes all high masks except 15 (its complement
    # would have lower height); the symmetric case excludes low masks except 0.
    # Hence at most nine masks. Above n=13 their maximum and the target move
    # together, while every distinct-top discount floor is nondecreasing.
    assert (
        70488
        + delta
        - (_few_cells(13, 16, invert=False) - _few_cells(10, 16, invert=False))
        <= limit
    )
    assert 11685 + delta - (slots - 256) <= limit

    # Projected four-row lookups and eight-row endpoints have <= S/2 cells.
    # Endpoint decoders have <=16 entries (two codes). All four-row decoders
    # have <=64 entries and <=32 set bits. Constant builds are a subset of the
    # full closure. Reads still charge every index; omitted inputs remove folds.
    # The third endpoint selector replaces a larger address weight with four.
    # Even charging all remaining array cells at 33 chars fits the gap.
    assert (
        max(_few_cells(n, 16, invert=p) for p in (False, True)) + 14 - 33 * (slots // 2)
        < limit
    )
    # Each affine input adds one read and at most five fixed XOR statements.
    # Constant readers add just a read. Their linear envelope stays below the
    # exponential cell term after the first checked arity.
    assert 400 + 150 * n < 32 * slots


def verify() -> None:
    """Check finite ranks, regime crossings and the sparse witness's pad positions."""
    _, *lines = _parameters(10).splitlines()
    rows = [list(map(int, line.split())) for line in lines]
    costs = {x: (b, c) for x, _, _, b, c in rows}
    caps = [_polarity_limit(10, list(range(16)), p, costs) for p in (0, 1)]
    data = [
        caps,
        *[[_few_cells(13, k, invert=p) for p in (False, True)] for k in range(1, 10)],
        *[row[1:] for row in rows],
    ]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "census"
        src = Path(__file__).with_name("higher_census.cpp")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", str(src), "-o", str(exe)], check=True
        )
        subprocess.run(
            [str(exe)],
            input="\n".join(" ".join(map(str, row)) for row in data) + "\n",
            text=True,
            check=True,
        )
    fifteen = max(
        sum(
            _polarity_limit(10, [m for m in range(16) if m != omitted], p, costs)
            for p in (0, 1)
        )
        for omitted in range(16)
    )
    for n, limit in ((11, 20045), (12, 36598), (13, 70488)):
        _check_routes(n, limit, fifteen)
        slots = 1 << (n - 2)
        assert limit == (
            _fixed(n) + 32 * slots + 1210 if n <= 12 else _fixed(n) + 33 * slots + 112
        )
        table = size_witness(n)
        sources = [_cm_build(table, n, list(range(n)), invert=p) for p in (False, True)]
        assert min(map(len, sources)) == limit
        if n == 13:
            # Every later array entry stores top code 8. Extending the address
            # chain above 1024 introduces no constants at these four pads.
            # Address bits >=4 distinguish cell 0 from cell 2^j (mask 14).
            # The first sixteen cells already distinguish all six low inputs.
            assert all(
                any(table[i] != table[i ^ (1 << bit)] for i in range(64))
                for bit in range(6)
            )
            for source, expected in zip(sources, ([56, 57], [68, 69]), strict=True):
                emitted = source.splitlines()
                start = emitted.index("s=z x+lineNumber,NOT PRINT.") + 1
                assert [
                    j + 1 for j in range(start, start + slots) if emitted[j] == _CM_PAD
                ] == expected
                assert all(
                    "lineNumber,NOT PRINT." not in line
                    for line in emitted[start : start + slots]
                )


if __name__ == "__main__":
    verify()
