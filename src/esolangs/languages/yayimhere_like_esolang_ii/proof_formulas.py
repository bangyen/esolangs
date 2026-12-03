"""Workspace terms for the lazy selector graph."""


def _source_limits(n: int) -> list[int]:
    """Bound unwrapped source length for each possible path crossing count."""
    # Unwrapped source maxima at heights zero, one and two. Each row
    # bounds a path with exactly c crossings; a crossed pair leaves one bit.
    older, previous = [331], [689]
    for height in range(2, n + 1):
        maximum = 1447 if height == 2 else (2708 << (height - 3)) - 69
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
        return 240169 if n == 1 else 258009

    children = _source_limits(n - 1)
    grandchildren = _source_limits(n - 2)
    maximum = (2708 << (n - 3)) - 67
    index_bits = (n + 1) * n.bit_length() - (1 << n.bit_length()) + 2

    def price(
        pairs: int, size: int, refs_saved: int, fixed_saved: int, leaf_end: int
    ) -> int:
        size = min(length, maximum, size + 2)
        width = (size + 7709 + 70 * n + 253 * pairs - 1).bit_length()
        refs = 14813 + 136 * n + 506 * pairs - refs_saved
        fixed = 81686 + 796 * n + 2277 * pairs - fixed_saved
        # Both leaves copy at least 7035 addresses from their source fragment.
        leaf_width = min(size - 1, leaf_end).bit_length()
        return refs * width + fixed + index_bits - 7035 * (width - leaf_width)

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
        peak = max(peak, price(pairs, 497 + grandchildren[0] + child, 4, -4, length))
    return peak


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the root cases at this program's length."""
    bound = _workspace_bound(n, len(program))
    if n % 2 and n >= 7:
        bound = min(bound, _two_zero_maximum(n, (n - 3) // 2))
    elif n >= 10:
        # See docs/proofs/yayimhere-workspace.md for the attaining path.
        maximum = max(_even_maximum(n), _two_zero_maximum(n, n // 2 - 2))
        bound = min(bound, maximum)
    return {"P": bound}


def _even_maximum(n: int) -> int:
    """Workspace of the maximum-crossing even witness."""
    width = n.bit_length()
    indices = (n + 1) * width - (1 << width) + 2
    return (14287 + 389 * n) * (n + 8) + 79299 + 3869 * (n // 2) + indices


def _two_zero_maximum(n: int, pairs: int) -> int:
    """Workspace after two ordinary zero routes and full-width remaining routes."""
    indices = (n + 1) * n.bit_length() - (1 << n.bit_length()) + 2
    refs = 14813 + 136 * n + 506 * pairs
    fixed = 81686 + 796 * n + 2277 * pairs + indices
    return (refs - 36) * (n + 9) + fixed - 248
