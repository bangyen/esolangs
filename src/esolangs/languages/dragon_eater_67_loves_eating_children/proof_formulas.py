"""Source counts for the counted templates; a shared template's exact terms."""

from functools import cache

from esolangs.languages.dragon_eater_67_loves_eating_children.generator import (
    _chunked,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_bounds,
)

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def execution_terms(n: int, program: str) -> dict[str, int]:
    """X: the exact worst steps of any route but the plain tree."""
    return {"X": _shared(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the exact peak of any route but the plain tree."""
    return {"W": _shared(n, program)[1]}


def _shared(n: int, program: str) -> tuple[int, int]:
    """Exact bounds where the tree formulas do not apply (shared.py).

    Only a shared template starts by building ``X = [E, hot]``: ``!v!v``.
    From n=6 the chunked tree may ship, whose chunk queue and decoder the
    tree formulas miss (n=11: 1,132 steps against their 343).
    """
    shared = program.startswith("!v!v!^!.^")
    if shared or n >= 6 or program.endswith(_COUNTED_TAIL):
        return shared_bounds(program)
    return 0, 0


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """R: the most characters the shorter of the tree and the chunked tree takes."""
    return {"R": min(11 * (1 << n) + 19 * n - 18, _chunked_cap(n)) if n >= 6 else 0}


@cache
def _chunked_cap(n: int) -> int:
    """Return the dearest table's shortest chunked tree.

    An item costs 2, 5, 6, 7 characters for 11, 10, 00, 01, and the
    complement's program swaps 11 with 00 and 10 with 01: 8 or 12 for the two,
    so every table's pair of programs takes at most parity's.  ``j`` items
    turned from 10 to 01 move 2 characters each from one to the other.
    """
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    plain, inverted = (
        [
            len(_chunked(parity, width, inverted=flag).source)
            for width in (n // 2 + 1, n // 2 + 2)
        ]
        for flag in (False, True)
    )
    low, high = min(plain), min(inverted)
    return max(min(low + 2 * j, high - 2 * j) for j in range(-n - 8, n + 9))
