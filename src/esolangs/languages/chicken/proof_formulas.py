"""Chicken execution terms: the widest input loop that still wins at arity n."""


def _ceil(a: int, b: int) -> int:
    return -(-a // b)


def loop_wins(n: int, m: int, prefix_lines: int, *, invert: bool = True) -> bool:
    """Whether a loop over inputs n-m..n-1 is strictly shorter than unrolled reads.

    Mirrors ``generator._program``: an unrolled read of input p is 31 + p
    chickens plus 16 to double the row, eight and two lines; the loop is
    195 + n chickens over 28 lines and its setup 29 + (n - m) over three.
    The base aligns to 2^(m-1) unrolled and 2^m looped.
    """
    if m < 1:
        return False
    start = n - m
    common = 2 + prefix_lines + invert + 1 + 3 + invert
    used_u, used_l = common + 10 * m - 2, common + 31
    stride_u, stride_l = 1 << (m - 1), 1 << m
    base_u, base_l = _ceil(used_u, stride_u), _ceil(used_l, stride_l)
    reads = 31 * m + m * start + m * (m - 1) // 2 + 16 * (m - 1)
    loop = 195 + n + 29 + start
    delta = (
        8 * (base_u - base_l + reads - loop)
        - 3
        + (base_u * stride_u - used_u)
        - (base_l * stride_l - used_l)
    )
    return delta > 0


def loop_width(n: int) -> int:
    """Largest M whose loop wins behind n - M negated folds and the quarter exit."""
    return max(
        (m for m in range(1, n + 1) if loop_wins(n, m, 13 * (n - m) + 24)),
        default=0,
    )


def execution_terms(n: int, _: str) -> dict[str, int]:
    """The widest winning loop, ``M``."""
    return {"M": loop_width(n)}
