"""Certify the seven-digit BrainIf source maximum at twenty-two inputs."""

from bisect import bisect_left
from functools import cache
from itertools import accumulate

from esolangs.languages.brainif.tests.formulas import _upper_chains

from .seven_digit_screen import Box, verify_deficits

P = 131072
N = 2 * P + 65536 + 275
TARGET = 18212248
CUT = 1000000
HEADS = list(_upper_chains(P))
STARTS = list(accumulate((w for w, _ in HEADS), initial=1))[:-1]
ENDS = [s + w - 1 for s, (w, _) in zip(STARTS, HEADS, strict=True)]
FRONTLOADED = [s + 3 * i for i, s in enumerate(STARTS)]


@cache
def _loss(ext: int) -> int:
    return sum(
        bisect_left(FRONTLOADED, c - ext, 1) - 1 for c in (100, 1000, 10000, 100000)
    )


@cache
def _prefix_loss(j: int, u: int, ext: int) -> int:
    debt = 0
    skips = 0
    for i, (_, slot) in enumerate(HEADS):
        if i:
            address = FRONTLOADED[i] - 3 * max(0, skips - u) + ext
            if address >= 100000:
                break
            debt += 6 - len(str(address))
        skips += slot >= j
    return debt


def _cap(box: Box) -> int:
    """Relax each integer interval in the direction of a longer source."""
    (d, dd), (k, kk), (v, vv), (b, bb), (f, ff), (t, tt), (z, zz) = box
    k = max(k, (65537 - dd) // 2, v)
    if k > kk:
        return 0
    nodes = N - d
    h = max(b, 256 - dd // 256)
    small = max(f + t + z, 21 if dd < 16 else (21 - dd) // 2)
    g = min(
        2 * nodes + 1 - (nodes - 1) // 2,
        2 * nodes + 1 - (2 * P - 1 - dd) // 2 - k - h - small,
    )
    base = 28 * nodes + 816 + 18 * g
    raw = base + g
    if raw <= TARGET:
        return raw
    assert STARTS[P - dd - 1] >= 100000
    ext = 3 * (bb + ff + tt) + 50 * zz
    before = 3 * (kk - v) + ext
    if dd == 0:
        idx = bisect_left(ENDS, CUT - before)
        j = max(0, 2 * (idx - P // 2) + 1) if idx < P else P
        high = P - bisect_left(STARTS, CUT - before)
    else:
        top = 4 * (P - 1) - (2 * P - 2 - dd) // 2
        stop = 1 + top + 4 * (P // 2) + before
        j = max(0, min(P - dd, 2 * ((CUT - stop + 3) // 4) - 2))
        suffix = (
            2 * nodes
            + 54
            + g
            - (CUT - 1)
            - 4 * max(0, 65536 - dd - kk)
            - 3 * (v + max(0, h - bb) + max(0, small - 1 - ff - tt))
        )
        if dd < 16 and not zz:
            suffix -= 50
        high = max(0, (suffix + 3) // 4) + dd
    late = min(P - j - v, P - k)
    if late < 0:
        return 0
    lower = 2 * (65536 + 276) + 1 - h - small
    below = max(0, 511 * b + 31 * f + 7 * t + 3 * z - 2 * dd)
    root = max(0, 4 * (511 + 38) - 8 * dd)
    if z and (ff == 1 or tt == 1) and dd < 16:
        root += 12
    head_loss = _loss(ext)
    value = (
        base + high + kk + late + min(late, vv * vv) + lower - below - root - head_loss
    )
    if value > TARGET and d == dd == 0 and all(a == b for a, b in box):
        # u suffix activations before the seven-digit address cut.
        peak = 0
        for u in range(min(k - v, P - j - v) + 1):
            remaining = min(P - j - v - u, P - k)
            upper = value - late - min(late, v * v) + remaining + min(remaining, v * v)
            if upper <= peak:
                break
            peak = max(peak, upper + head_loss - _prefix_loss(j, u, ext))
        value = peak
    return value


def verify() -> None:
    """Cover every deficit, including intact layers and the attaining profile."""
    verify_deficits(N, TARGET, (0, 32768, 88, 1, 1, 1, 1), _cap)


if __name__ == "__main__":
    verify()
