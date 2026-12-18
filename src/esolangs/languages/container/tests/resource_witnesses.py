"""Truth tables attaining Container's source bounds."""

from esolangs.languages.container.generator import block_bits


def alternating_with_defect(n: int, defect: int, start: int) -> str:
    """Alternate bits except at a single transition."""
    return alternating_with_defects(n, (defect,), start)


def alternating_with_defects(n: int, defects: tuple[int, ...], start: int) -> str:
    """Alternate except at the listed transition rows."""
    return "".join(
        str((row ^ start ^ sum(row >= defect for defect in defects)) & 1)
        for row in range(1 << n)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table attaining the default source maximum at this arity."""
    if n == 1:
        return ("10",)
    if n <= 3:
        return (alternating_with_defect(n, 1, 0),)
    # Found by exhaustion at n=4 and local search at n=5 (454 is an upper
    # bound there): nested 0010/1110 runs the tree and threshold both pay for.
    if n == 4:
        return ("0010010011100100",)
    if n == 5:
        return ("11010010010011100100111001000100",)
    if n <= 7:
        return ("11010010" * ((1 << (n - 3)) - 1) + "11110101",)
    return (packed_witness(n),)


def packed_witness(n: int) -> str:
    """Cycle through descending decimal bands, tagging blocks by row."""
    s = block_bits(n)
    size = 1 << s
    high = n - s
    limit = (1 << size) - 1
    cut = 10 ** (len(str(limit)) - 1)
    top, slack = divmod(limit, cut)
    span = slack // (top + 1) + 1
    pattern = ((1 << size) - 1) * 2 // 3
    words = []
    for i in range(1 << high):
        rank = top - i % (top + 1)
        if n < 14:
            reverse = int(f"{i:0{high}b}"[::-1], 2)
            value = rank * (cut + span - 1) + (reverse + pattern) % span
        else:
            # Odd parity makes every suffix coordinate essential in a rank-zero block.
            tag = 2 * i + (1 ^ (i.bit_count() & 1))
            value = rank * (cut + (1 << (high + 1))) + tag
        words.append(f"{value:0{size}b}")
    return "".join(words)
