"""Certify the eighteen-input BrainIf source maximum by layer deficit."""

from bisect import bisect_left
from functools import cache
from itertools import accumulate

from esolangs.languages.brainif.tests.formulas import _upper_chains

P = 16384
N = 2 * P + 275
TARGET = 1786226
WIDTHS = tuple(width for width, _ in _upper_chains(P))
STARTS = tuple(accumulate(WIDTHS, initial=1))[:-1]
ENDS = tuple(a + w - 1 for a, w in zip(STARTS, WIDTHS, strict=True))


@cache
def _loss(early: int, extension: int) -> int:
    """Count short high-head jumps, even frontloading every early attachment."""
    return sum(
        max(0, 5 - len(str(a + 3 * min(i, early) + extension)))
        for i, a in enumerate(STARTS[:2200])
        if i
    )


def _near_full(d: int) -> int:
    best = 0
    for b in range(1, 257):
        for f in range(1, 17):
            for t in range(1, 5):
                for z in (0, 1):
                    ext = 3 * (f + t) + 50 * z
                    if d:
                        stop = (
                            1
                            + 4 * (P - 1)
                            - (2 * P - 2 - d) // 2
                            + 4 * (P // 2)
                            + 3 * b
                            + ext
                        )
                        j = 2 * ((100000 - stop + 3) // 4) - 2
                    else:
                        first = bisect_left(ENDS, 100000 - 3 * b - ext)
                        assert first >= P // 2
                        j = 2 * (first - P // 2) + 1
                    if j > b * b + b:
                        continue
                    for k in range(max((257 - d) // 2, b), 257):
                        g = 3 * P + 531 - k - d - int(d == 1)
                        late = P - j - k + b
                        if d:
                            suffix = (
                                2 * (N - d)
                                + 54
                                + g
                                - 99999
                                - 4 * max(0, 256 - d - k)
                                - 3 * (k - b)
                            )
                            high = max(0, (suffix + 3) // 4) + d
                        else:
                            high = P - bisect_left(STARTS, 100000 - 3 * b - ext)
                        bonus = (
                            high
                            + 553
                            - 21
                            - 31 * f
                            + 2 * d
                            - 7 * t
                            - 3 * z
                            + k
                            + late
                            + min(late, (k - b) ** 2)
                        )
                        root = 114 - 6 * d + 9 * int(bool(z) and (f == 1 or t == 1))
                        bound = 28 * (N - d) + 816 + 17 * g + bonus - root
                        if bound - _loss(256, 110) < TARGET:
                            continue
                        for early in range(1, b + 1):
                            narrow = max(0, j - b - (b - early) ** 2) + max(
                                0, j - b - (b * b - early * early)
                            )
                            best = max(best, bound - narrow - _loss(early, ext))
    return best


def _other_deficit(d: int) -> int:
    nodes = N - d
    gotos = 2 * nodes - (nodes - 1) // 2 + 1
    raw = 28 * nodes + 816 + 18 * gotos
    if raw <= TARGET:
        return raw
    upper = 4 * (P - 1) - (2 * P - 2 - d) // 2
    best = 0
    for k in range(max(1, (257 - d) // 2), 257):
        g = min(gotos, 2 * nodes + 1 - (2 * P - 1 - d) // 2 - k - max(0, (21 - d) // 2))
        if d < 29:
            g = min(g, 3 * P + 531 - k - d + int(d >= 16))
        loss = _loss(k, 110) + max(0, 108 - 6 * d) if d <= 28 else 0
        for b in range(k + 1):
            stop = 1 + upper + 4 * (P // 2) + 3 * (b + 16 + 4) + 54
            j = 2 * ((100000 - stop + 3) // 4) - 2
            if j > b * b + b:
                continue
            late = P - j - k + b
            suffix = 2 * nodes + 54 + g - 99999 - 4 * max(0, 256 - d - k) - 3 * (k - b)
            high = max(0, (suffix + 3) // 4) + d
            lower = 553 - max(0, (21 - d) // 2) - max(0, 36 - 2 * d)
            bonus = high + lower + k + late + min(late, (k - b) ** 2)
            if d <= 4:
                candidates = []
                for f in range(1, 17):
                    first = 2 * ((100000 - stop + 3 * (16 - f) + 3) // 4) - 2
                    if first > b * b + b:
                        continue
                    tail = P - first - k + b
                    candidates.append(
                        high
                        + 553
                        - 21
                        - (38 - 2 * d)
                        - (f - 1) * (31 - 2 * d)
                        + k
                        + tail
                        + min(tail, (k - b) ** 2)
                    )
                if not candidates:
                    continue
                bonus = min(bonus, max(candidates))
            best = max(best, 28 * nodes + 816 + 17 * g + min(g, bonus) - loss)
    return best


def verify() -> None:
    """Screen all deficits; complete layers attain the surviving cap."""
    assert _near_full(0) == TARGET
    for d in (1, 2):
        assert _near_full(d) <= TARGET
    for d in range(3, N):
        assert _other_deficit(d) <= TARGET, d
    print("Verified", TARGET)


if __name__ == "__main__":
    verify()
