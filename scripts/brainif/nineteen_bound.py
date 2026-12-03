"""Price six-digit targets in the nineteen-input BrainIf DAG."""

from bisect import bisect_left
from functools import cache
from itertools import accumulate

from esolangs.languages.brainif.tests.formulas import _upper_chains

P = 32768
N = 2 * P + 275
TARGET = 3611174
STARTS = tuple(accumulate((width for width, _ in _upper_chains(P)), initial=1))[:-1]


@cache
def _loss(before_cut: int, extension: int) -> int:
    """Count high-head digit losses after frontloading the short attachments."""
    first = max(1, before_cut)
    return sum(
        bisect_left(STARTS, cut - extension - 3 * before_cut, lo=first)
        - first
        + sum(STARTS[i] + 3 * i + extension < cut for i in range(1, first))
        for cut in (100, 1000, 10000, 100000)
    )


def _price(d: int) -> int:
    nodes = N - d
    gotos = 2 * nodes + 1 - (nodes - 1) // 2
    raw = 28 * nodes + 816 + 18 * gotos
    if raw <= TARGET:
        return raw
    # The first P-d high heads exist, including every start below the last cut.
    assert STARTS[P - d - 1] >= 100000
    best = 0
    for k in range(max(1, (257 - d) // 2), 257):
        repeats = max(0, P - d - k)
        if repeats > k * k:
            continue
        g = min(gotos, 2 * nodes + 1 - (2 * P - 1 - d) // 2 - k - max(0, (21 - d) // 2))
        if d < 29:
            g = min(g, 3 * P + 531 - k - d + int(d >= 16) - int(d == 1))
        base = 28 * nodes + 816 + 18 * g
        for b in range(1, k + 1):
            pair_loss = max(0, repeats - (k - b) ** 2) + max(
                0, repeats - (k * k - b * b)
            )
            coarse = base - pair_loss - _loss(b, 110) - max(0, 152 - 8 * d)
            if d or coarse < TARGET:
                best = max(best, coarse)
                continue
            for f in range(1, 17):
                for t in range(1, 5):
                    for z in (0, 1):
                        root = 152 + 9 * int(bool(z) and (f == 1 or t == 1))
                        lower = 31 * (f - 1) + 7 * (t - 1) + 3 * z
                        loss = _loss(b, 3 * (f + t) + 50 * z)
                        best = max(best, base - pair_loss - root - lower - loss)
    return best


def verify() -> None:
    """Bound every node deficit and check equality at complete layers."""
    assert _price(0) == TARGET
    for d in range(1, N):
        assert _price(d) <= TARGET, d
    print("Verified", TARGET)


if __name__ == "__main__":
    verify()
