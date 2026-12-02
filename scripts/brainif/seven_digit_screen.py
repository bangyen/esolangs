"""Integer interval screen for the seven-digit BrainIf address regimes."""

from collections.abc import Callable

type Box = tuple[tuple[int, int], ...]


def _screen(box: Box, price: Callable[[Box], int], target: int) -> None:
    value = price(box)
    if value <= target:
        return
    # Split the count with the largest potential character effect first.
    weights = (48, 17, 3, 511, 31, 7, 9)
    widths = [(hi - lo) * w for (lo, hi), w in zip(box, weights, strict=True)]
    index = max(range(len(box)), key=widths.__getitem__)
    assert widths[index], (value, box)
    lo, hi = box[index]
    mid = (lo + hi) // 2
    for half in ((lo, mid), (mid + 1, hi)):
        _screen((*box[:index], half, *box[index + 1 :]), price, target)


def verify_deficits(
    total: int, target: int, peak: tuple[int, ...], price: Callable[[Box], int]
) -> None:
    """Screen every node deficit and check the predicted equality case."""
    assert price(tuple((n, n) for n in peak)) == target
    first = 0
    while first < total:
        last = first if first < 32 else min(total - 1, 2 * first - 1)
        nodes = total - first
        if 28 * nodes + 816 + 19 * (2 * nodes + 1 - (nodes - 1) // 2) <= target:
            break
        _screen(
            (
                (first, last),
                (max(1, (65537 - last) // 2), 65536),
                (0, 65536),
                (1, 256),
                (1, 16),
                (1, 4),
                (0, 1),
            ),
            price,
            target,
        )
        first = last + 1
    print("Verified", target)
