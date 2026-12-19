"""Source counts for the counted templates; a shared template's exact terms."""

from functools import cache
from itertools import product

from esolangs.languages.dragon_eater_67_loves_eating_children.generator import (
    _LAST,
    _chunked,
    _constant,
    _tree,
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
    return {"R": _race(n) if n >= 6 else 0}


@cache
def _race(n: int) -> int:
    """Price both trees against the table's ones, in O(T^2).

    A chunk of ``m`` rows takes at most ``2m`` characters and 3 a one, so the
    chunked tree costs at most a constant plus ``3k`` on ``k`` ones; a skip
    only saves.  The tree's dearest body at every ``k`` comes from a max-plus
    product per height.  Halves with equal ones may differ, so the product
    lets them; that a table must also outlast the shared route only lowers
    the maximum.
    """
    full = len("[,,v^!!.],[,v^!.],")
    body = [0] * 5
    for rows in product((0, 1), repeat=4):
        a, b, c, d = rows
        zero, one = len(_LAST[a, b]), len(_LAST[c, d])
        # An empty child's ``v^`` cancels.
        halves = [(size or -2) for size in (zero, one)]
        cost = halves[0] + 4 if rows[:2] == rows[2:] else full + sum(halves)
        if len(set(rows)) == 1:
            cost = len(_constant(rows[0], 2))
        body[sum(rows)] = max(body[sum(rows)], cost)
    for height in range(3, n + 1):
        half = len(body)
        wide = [0] * (2 * half - 1)
        for i, left in enumerate(body):
            wide[2 * i] = max(wide[2 * i], left + 4)
            for j in range(i, half):
                wide[i + j] = max(wide[i + j], full + left + body[j])
        for bit in (0, 1):
            wide[bit * (2 * half - 2)] = len(_constant(bit, height))
        body = wide
    # Parity distinguishes every half and chunk, so it pays both frames whole.
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    chunked = len(_chunked(parity, (n + 3) // 2).source) - 3 * (1 << (n - 1))
    tree = len(_tree(parity).source) - _parity_body(n)
    return max(min(tree + cost, chunked + 3 * k) for k, cost in enumerate(body))


def _parity_body(n: int) -> int:
    """Characters of parity's tree body: ``01`` costs none, ``10`` ``_LAST``'s."""
    even, odd = 0, len(_LAST[1, 0])
    for _ in range(n - 1):
        both = len("[,,v^!!.],[,v^!.],") + even + odd - 2 * (not even or not odd)
        even = odd = both
    return even
