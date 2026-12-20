"""Source terms of a shared-route program; zero for a tree."""

from esolangs.generation.lookup import de_bruijn
from esolangs.languages.kxgxyo.generator import _tree
from esolangs.languages.kxgxyo.lookup import (
    _WIDEST,
    _countdown,
    _entries,
    _program,
)
from esolangs.languages.kxgxyo.shared import stack_bounds


def route_sizes(table: str) -> dict[str, int]:
    """The tree route's length; the shipped program is never longer."""
    return {"tree": len(_tree(table))}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: a shared or lookup program's exact worst steps to its first repeat."""
    bounds = stack_bounds(program, n)
    return {"K": bounds[0] if bounds else 0}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: its peak stack bits and highest index on a row, and the input cursor."""
    bounds = stack_bounds(program, n)
    return {"W": bounds[1] + n.bit_length() if bounds else 0}


def scaling_chars(n: int, _program: str = "") -> int:
    """The worst size through n=4, then the lookup with its widest entries."""
    exhaustive = (31, 54, 98, 156)
    if n <= len(exhaustive):
        return exhaustive[n - 1]
    # An ignored input costs ``a o``; below two inputs the tree is shorter.
    return max(_widest_lookup(u) + 4 * (n - u) for u in range(2, n + 1))


def _widest_lookup(u: int) -> int:
    """The least size over the entry and group widths, no entry a repeat."""
    sizes = []
    for m in range(min(_WIDEST, u - 1) + 1):
        # A word of ones starts latest but one: both positions cost the most.
        high = (1 << (1 << m)) - 1
        answer = _countdown(de_bruijn(1 << m)) if m else _entries("01", 0)[1]
        entries = [high, high - 1] * (1 << (u - m - 1))
        middle = (u - m + 1) // 2
        for q in range(max(1, middle - 1), min(u - m, middle + 1) + 1):
            spelled = len(_program(entries, answer, (1,) * u, q, m))
            closing = len(str(1 + (high << q))) - len(str(1 + sum(entries[: 1 << q])))
            sizes.append(spelled + (closing << (u - m - q)))
    return min(sizes)
