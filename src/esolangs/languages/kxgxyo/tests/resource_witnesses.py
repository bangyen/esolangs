"""Witnesses for kxgxyo's exact resource bounds."""


# n=5: the exact maximum 477 (tree 477, shared 495), found by hill-climbing
# in December 2026 and proved maximal by exhaustive enumeration over the
# 2-bit block assignments (see the scaling comment in language.toml).
_MAX_N5 = "00101001100101101011011001101001"

# n=6: best shipped 910 (tree 910, shared 913), found by annealing on
# shipped size in December 2026 (10 restarts converge to 910); the
# earlier hunt best was 906. Profile m = [1, 2, 4, 8, 9, 2, 0].
_MAX_N6 = "0100011001101001100110000110001010111001100101100001100111011110"


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: a full tree with half its last-level pairs 10; at n=1, 10."""
    if n == 1:
        return ("10",)
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 5:
        return (parity, _MAX_N5)
    if n == 6:
        return (parity, _MAX_N6)
    return (parity,)
