"""Witnesses for kxgxyo's exact resource bounds."""


# n=5: the exact maximum 477 (tree 477, shared 495), found by hill-climbing
# in December 2026 and proved maximal by exhaustive enumeration over the
# 2-bit block assignments (see the scaling comment in language.toml).
_MAX_N5 = "00101001100101101011011001101001"


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: a full tree with half its last-level pairs 10; at n=1, 10."""
    if n == 1:
        return ("10",)
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 5:
        return (parity, _MAX_N5)
    return (parity,)
