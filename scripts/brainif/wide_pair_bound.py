"""Verify the complete seven-digit pair supplies at 23 through 25 inputs."""

from bisect import bisect_left
from functools import cache
from itertools import accumulate
from math import isqrt

from esolangs.languages.brainif.tests.formulas import _upper_chains

from .seven_digit_screen import Box, verify_deficits


def verify(arity: int, target: int) -> None:
    """Prove that no feasible pair supply exceeds the witness size."""
    slots = 1 << (arity - 5)
    total = 2 * slots + 65536 + 275
    starts = tuple(accumulate((width for width, _ in _upper_chains(slots)), initial=1))[
        :-1
    ]
    attached = tuple(start + 3 * i for i, start in enumerate(starts))

    @cache
    def high_loss(early: int, extension: int) -> int:
        split = max(1, early)
        return sum(
            bisect_left(attached, cut - extension, 1, split)
            - 1
            + bisect_left(starts, cut - extension - 3 * early, split)
            - split
            for cut in (100, 1000, 10000, 100000, 1000000)
        )

    def price(box: Box) -> int:
        (d, dd), (k, kk), (v, vv), (b, bb), (f, ff), (t, tt), (z, zz) = box
        k = max(k, (65537 - dd) // 2, v)
        if k > kk:
            return 0
        nodes = total - d
        octets = max(b, 256 - dd // 256)
        small = max(f + t + z, 21 if dd < 16 else (21 - dd) // 2)
        gotos = min(
            2 * nodes + 1 - (nodes - 1) // 2,
            2 * nodes + 1 - (2 * slots - 1 - dd) // 2 - k - octets - small,
        )
        raw = 28 * nodes + 816 + 19 * gotos
        if raw <= target:
            return raw
        assert starts[slots - dd - 1] >= 1000000
        repeats = max(0, slots - dd - kk)
        short = max(0, k - vv)
        pair_loss = max(0, repeats - vv**2) + max(0, repeats - (kk**2 - short**2))
        root = max(0, 4 * (511 + 38) - 8 * dd)
        if z and (ff == 1 or tt == 1) and dd < 16:
            root += 12
        lower = max(0, 511 * b + 31 * f + 7 * t + 3 * z - 2 * dd)
        return (
            raw
            - pair_loss
            - root
            - lower
            - high_loss(kk - v, 3 * (bb + ff + tt) + 50 * zz)
        )

    wide = isqrt(slots - 32768 - 1) + 1
    verify_deficits(total, target, (0, 32768, wide, 1, 1, 1, 0), price)


if __name__ == "__main__":
    for n, size in ((23, 33259431), (24, 62900544), (25, 122155551)):
        verify(n, size)
