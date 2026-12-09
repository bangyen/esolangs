"""CreativeScript v2 fold lines: the most head lines a shipped fold adds.

A fold ships only when its text fits D + 29 characters, D the literal's
digits.  Past the three plain head lines a stretch-and-zero-run pair adds
18 lines in 192 characters and nothing does better (notes in language.toml),
so the extra lines are periodic in the X = D - 3 characters left.
"""

from decimal import Decimal


def fold_lines(n: int) -> int:
    """R: the most lines a fold adds past the plain head at arity n >= 10."""
    x = Decimal(2 ** (1 << n) - 1).adjusted() + 1 - 3
    r = x % 192
    return 18 * (x // 192) + (r + 2 * (r >= 86) + 2 * (r >= 106)) // 11


def execution_terms(n: int, program: str) -> dict[str, int]:
    """R for the execution and workspace cases from n=10."""
    del program
    return {"R": fold_lines(n) if n >= 10 else 0}
