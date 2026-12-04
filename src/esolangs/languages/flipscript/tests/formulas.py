"""Flipscript source maxima and the first-encounter jump ceiling."""

from decimal import Decimal

_EXACT_SIZES = (64, 114, 197, 303, 517, 367, 450, 625, 940)


def _odd_digits(end: int, digits: int) -> int:
    """Total decimal digits of the odd numbers through the odd endpoint."""
    return (end + 1) // 2 * digits - (10**digits - 10) // 18


def _jump_ceiling(n: int) -> int:
    """Price one short difference for each pair of newly encountered children."""
    # The two terminal read runs, both outputs and the intervening stop.
    lines = 2 * n + 1
    size = 28 * (n - 1) + len('start(0)\noutput("0")\nstop\noutput("1")')
    children = 0
    gap_digits = Decimal(lines).adjusted() + 1
    size -= _odd_digits(lines, gap_digits)
    for height in range(1, n + 1):
        slots = 1 << (n - height)
        # Clamp before constructing a mask alphabet larger than the layer.
        nodes = slots if 1 << height > n - height else (1 << (1 << height)) - 2
        lines += 2 * nodes
        revisits = min(nodes, 2 * nodes - children)
        size += nodes * 24 + revisits * (gap_digits + 1)
        children, gap_digits = nodes, Decimal(lines).adjusted() + 1
    return size + _odd_digits(lines, gap_digits)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the fixed decoder and banks, or the large-arity diagram ceiling."""
    if n <= 9:
        return {"F": _EXACT_SIZES[n - 1]}
    if n <= 62:
        banks = 1 << (n - 9)
        high_read = len("num X=input\nnum H=H*2+X\n")
        return {
            "F": 1190 + (n - 10) * high_read + (banks - 2) * 206 + len(str(banks)) - 1
        }
    return {"F": _jump_ceiling(n)}
