"""Subleq's emitted characters: the shorter of packed decoder and hoisted tree."""

from tests.proofs._packed_subtract import packed_chars
from tests.support.witness_tables import split_residuals as _tests


def _tree(n: int, _: str) -> int:
    """Hoisted tree: n reads of 3 instructions, K tests, at most K - 1 jumps, 2 leaves.

    A test is 3, 7 + input, address; a zero edge to a placed subtree is the
    jump 0 0 address (the first zero edge is never placed); a leaf is an out and
    a halt.  Every address is at most that of the instruction past the last.
    """
    k = _tests(n)
    base = 7 + n
    top = len(str(base + 3 * (n + 2 * k + 3 + 2 * n)))
    reads = sum(
        4 + 3 * len(str(7 + i)) + sum(len(str(base + 9 * i + d)) for d in (3, 6, 9))
        for i in range(n)
    )
    cells = base + 9 * n + 3 * (2 * k + 3)
    return (
        cells - 1
        + 10 + len(str(base)) + n  # entry jump, constants, the n bit cells
        + reads
        + k * (1 + len(str(6 + n)) + top)  # tests
        + (k - 1) * (2 + top)  # jumps
        + 2 * (7 + top)  # out and halt, two leaves
    )  # fmt: skip


def scaling_terms(n: int, p: str) -> dict[str, int]:
    """Price both routes through eight inputs and the packed ceiling thereafter."""
    return {"A": packed_chars(n, direct=True), "H": _tree(n, p) if n <= 8 else 0}
