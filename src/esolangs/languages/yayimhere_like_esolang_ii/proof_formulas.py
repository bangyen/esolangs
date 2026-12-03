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


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Return the tree's all-table maximum P and the counted bound Q.

    Both are used from seven inputs.
    """
    counted = _counted_workspace(n, len(source))
    if n <= 6:
        tree = (240169, 258009, 272669, 289391, 312548, 330321)[n - 1]
        return {"P": tree, "Q": counted}
    maximum = _two_zero_maximum(n, (n - 3) // 2)
    if n % 2 == 0:
        maximum = max(maximum, _even_maximum(n))
    return {"P": maximum, "Q": counted}


def _counted_widths(n: int) -> list[int]:
    """Bound the values at each let-bound level d = 2..n of a counted program.

    Level d's values are the distinct length n-d+2 profile slices: at most
    d, and at most 2^(n-d+2).
    """
    return [min(d, 1 << (n - d + 2)) for d in range(2, n + 1)]


def _counted_level(m: int, value: int, carry: int, share: int, route: int) -> int:
    """Bound one let-bound level's cost from its m values.

    A level costs value*m, less per skip, plus carry for each later value a
    name passes (C), share for each later value that also uses it (S), and
    route for each outer name routed through an inner one's combinator
    (PL).  Each value after the first introduces at most one new name, so
    name i first occurs at value i-1 or later and at most m+1 names exist:
    C+S <= 2(m-1)+(m-1)(m-2)/2, S <= 2m-2 and PL <= m(m+1)(m+2)/6.
    """
    passes = 2 * (m - 1) + (m - 1) * (m - 2) // 2
    pairs = m * (m + 1) * (m + 2) // 6
    return value * m + carry * passes + (share - carry) * (2 * m - 2) + route * pairs


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Return V, the let-bound levels' step bound for a counted program."""
    return {"V": sum(_counted_level(m, 23, 12, 85, 14) for m in _counted_widths(n))}


def _counted_workspace(n: int, length: int) -> int:
    """Bound a counted program's workspace, every address at full width.

    Application nodes: 28 for the root, the levels, at most 135 per inner
    decision and 141 for the last, and 7365 for a leaf.  Other nodes: one,
    at most four per decision and 306 for a leaf.  An application costs
    9 bits besides its addresses, another node at most 57.  The argument
    stack holds at most 10 more addresses than the widest level has names.
    """
    apps = 28 + sum(_counted_level(m, 14, 6, 43, 7) for m in _counted_widths(n))
    apps += 135 * (n - 1) + 141 + 7365
    others = 4 * n + 307
    width = (length + 3 + apps + others).bit_length()
    widest = max(min(d + 1, 1 << (n - d + 1)) for d in range(n + 1))
    graph = apps * (9 + 2 * width) + others * (57 + 2 * width) + 196
    return graph + (12 + widest) * width + n + 9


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
