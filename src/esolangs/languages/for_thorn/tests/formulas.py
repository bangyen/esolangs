"""Exact Forþ source size across all truth tables."""


def _chars(n: int, _: str) -> int:
    """Price the smallest fixed lookup or the exhaustive one- and two-bit maxima."""
    if n < 3:
        return (27, 33)[n - 1]
    k = min(n, 11)
    return ((1 << (k - 2)) + 6 * k + 39) * (1 << (n - k)) - 10
