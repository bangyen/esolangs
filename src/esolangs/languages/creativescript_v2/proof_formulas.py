"""CreativeScript v2 fold lines: the most head lines a shipped fold adds.

A fold ships only when its text fits D + 29 characters, D the literal's
digits.  Past the three plain head lines a stretch-and-zero-run pair adds
18 lines in 192 characters and nothing does better (notes in language.toml),
so the extra lines are periodic in the X = D - 3 characters left.
"""

from decimal import Decimal

from esolangs.generation.reachable import row_bounds


def fold_lines(n: int) -> int:
    """R: the most lines a fold adds past the plain head at arity n >= 10."""
    x = Decimal(2 ** (1 << n) - 1).adjusted() + 1 - 3
    r = x % 192
    return 18 * (x // 192) + (r + 2 * (r >= 86) + 2 * (r >= 106)) // 11


def execution_terms(n: int, program: str) -> dict[str, int]:
    """R for the execution and workspace cases from n=10."""
    del program
    return {"R": fold_lines(n) if n >= 10 else 0}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the bits of the all-ones or the all-zeros row, whichever is larger.

    An input enters as one factor, ``(q-1)x+1`` or ``q-(q-1)x``, and the
    literal, the powers q and the line counter do not depend on it, so
    every variable is monotone in each input, all in one direction.
    """
    return {"W": row_bounds("CreativeScript v2", program, ((0,) * n, (1,) * n))[1]}
