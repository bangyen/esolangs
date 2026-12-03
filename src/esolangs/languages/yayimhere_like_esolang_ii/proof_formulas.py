"""Workspace terms for the lazy selector graph."""


def _source_limits(n: int) -> list[int]:
    """Bound unwrapped source length for each possible path crossing count."""
    # Unwrapped source maxima at heights zero, one and two. Each row
    # bounds a path with exactly c crossings; a crossed pair leaves one bit.
    older, previous = [563], [1195]
    for height in range(2, n + 1):
        maximum = 2459 if height == 2 else (4458 << (height - 3)) - 69
        current = [maximum]
        for crossings in range(1, (height - 1) // 2 + 1):
            # A plain node can carry an unrestricted sibling; this also
            # dominates a skip. A crossed pair emits its two grandchildren.
            crossed = 497 + older[0] + older[crossings - 1]
            plain = (
                69 + previous[0] + previous[crossings]
                if crossings < len(previous)
                else 0
            )
            current.append(min(maximum, max(plain, crossed)))
        older, previous = previous, current

    return previous


def _workspace_bound(n: int, length: int) -> int:
    """Bound workspace by the first selector and its selected child."""
    if n < 3:
        return 181526 if n == 1 else 191527

    children = _source_limits(n - 1)
    grandchildren = _source_limits(n - 2)
    maximum = (4458 << (n - 3)) - 67
    index_bits = (n + 1) * n.bit_length() - (1 << n.bit_length()) + 2

    def price(
        pairs: int, size: int, refs_saved: int, fixed_saved: int, leaf_end: int
    ) -> int:
        size = min(length, maximum, size + 2)
        width = (size + 5553 + 70 * n + 253 * pairs - 1).bit_length()
        refs = 10499 + 136 * n + 506 * pairs - refs_saved
        fixed = 62321 + 796 * n + 2277 * pairs - fixed_saved
        # Both leaves copy at least 4368 addresses from their source fragment.
        leaf_width = min(size - 1, leaf_end).bit_length()
        return refs * width + fixed + index_bits - 4368 * (width - leaf_width)

    peak = 0
    for pairs, child in enumerate(children):
        plain = 69 + children[0] + child
        # Four references in either ordinary branch name the wrapper's final
        # i at address zero. Removing four full-width references costs 4 bits.
        peak = max(
            peak,
            price(pairs, plain, 20, 110, length),
            price(pairs, plain, 4, -4, child + 1),
            price(pairs, 34 + child, 78, 432, length),
        )
    for pairs, child in enumerate(grandchildren, start=1):
        peak = max(peak, price(pairs, 497 + grandchildren[0] + child, 0, 0, length))
    return peak


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the root cases at this program's length."""
    return {"P": _workspace_bound(n, len(program))}
