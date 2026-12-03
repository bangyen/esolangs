"""Workspace terms for the lazy selector graph."""


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Bound path crossings compatible with the emitted length, then address width."""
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

    length = len(program)
    pairs = max(c for c, size in enumerate(previous) if length <= size + 2)
    nodes = 5553 + 70 * n + 253 * pairs
    return {"K": pairs, "B": (length + nodes - 1).bit_length()}
