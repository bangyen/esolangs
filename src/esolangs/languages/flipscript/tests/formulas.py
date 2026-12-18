"""Flipscript source maxima and the first-encounter jump ceiling."""

from decimal import Decimal

# n=5 is the packed lookup with a ten-digit word (the diagram reached 517).
_EXACT_SIZES = (64, 114, 197, 303, 296, 367, 450, 625, 940)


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


def sweep_size(n: int, prefix: int) -> int:
    """Price a complete tree of widest banks, including every line separator."""
    height = n - prefix
    groups = 1 << height
    banks = 1 << (prefix - 9)
    header = 731 + 24 * (prefix - 10) + len(str(banks))
    group = 206 * banks + 86 + len(str(2 * banks + 7)) + len(str(2 * banks + 8))
    nodes = 162 * (groups - 2) + 83 + 36 * (groups - height - 1)
    return header + 57 + groups * group + nodes


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the winning diagram, direct bank lookup or swept lookup."""
    if n <= 9:
        return {"F": _EXACT_SIZES[n - 1]}
    if n <= 62:
        banks = 1 << (n - 9)
        high_read = len("num X=input\nnum H=H*2+X\n")
        return {
            "F": 1190 + (n - 10) * high_read + (banks - 2) * 206 + len(str(banks)) - 1
        }
    return {"F": 256 << n}


def sweep_steps(n: int, prefix: int) -> int:
    """Count both directions of each pass, including expired decay lines."""
    height = n - prefix
    groups = 1 << height
    header = 61 + 2 * (prefix - 10)
    total = header + 3 + height + 3 * (height - 1) + groups * (5 * height + 3)
    for level in range(1, height + 1):
        timers = level - 1
        visits = height * timers - timers * (timers - 1) // 2
        forward = height * (2 + timers) + visits
        if level == height:
            forward += timers + 3
            lines = 6 + 2 * timers
        else:
            forward += timers + 11 + 2 * (height - level - 1)
            lines = 10 + 2 * timers
        total += (forward + (height - 1) * lines) * (groups >> level)
    return total
