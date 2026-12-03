"""Source ceilings for the indirect packed decoder and shared tree."""

from tests.proofs._packed_subtract import packed_chars


def _distinct(n: int, d: int) -> int:
    """Most distinct tested subtables at depth d: differing halves, at most 2^d."""
    m = n - d
    return min(2**d, 2 ** (2**m) - 2 ** (2 ** (m - 1)))


def tree_chars(n: int, _: str = "") -> int:
    """Bound on the hoisted tree route: n + 2K + 3 instructions, K distinct tests.

    Compaction only removes cells and lowers addresses; this original
    envelope still bounds either polarity. Each test is placed once; its
    zero edge falls through or jumps (one
    instruction), its one edge is a data cell; two leaf pairs.  Every
    instruction cell is at most the widest data address.
    """
    k = sum(_distinct(n, d) for d in range(n))
    ins, tg = n + 2 * k + 3, k + 2
    cb = 13 + 2 * n + tg
    pre = 9 + 8 + len(str(cb))
    data = 9 + 3 + n + n * len(str(cb + 3 * n)) + tg * len(str(cb + 3 * ins))
    tail = 4 * (len(str(cb + 3 * ins + 1)) + 1)
    return pre + data + 4 + 2 * n + tg + 3 * ins * (len(str(cb)) + 1) + tail


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price only the routes admitted at this arity."""
    return {
        "A": packed_chars(n, direct=False) if n >= 5 else 0,
        "Q": tree_chars(n) if n <= 10 else 0,
    }
