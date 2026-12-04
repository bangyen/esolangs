"""Attaining Painfuck truth tables."""


def _size_table(n: int) -> str:
    """Pair distinct maximal tails, balancing their aligned occurrences."""
    if n == 1:
        return "11"
    # XOR and its inverse, OR/NOR, and the two implications.
    tails = ("0110", "0111", "1000", "1001", "1011", "1101")
    if n == 2:
        return tails[0]
    octets = [
        tails[i] + tails[(i + shift) % len(tails)]
        for shift, count in ((1, 6), (2, 6), (3, 4))
        for i in range(count)
    ]
    words = octets[: 1 << (n - 3)]
    for height in range(4, n + 1):
        count = len(words)
        parents = min(count * count // 2, 1 << (n - height))
        if 2 * parents == count:
            words = [words[2 * i] + words[2 * i + 1] for i in range(parents)]
        else:
            words = [
                words[i % count] + words[(i + 2 * (i // count) + 1) % count]
                for i in range(parents)
            ]
    return words[0]


def resource_tables(n: int) -> tuple[str, ...]:
    """The streaming size witness and the table taking the most commands."""
    if n <= 4:
        steps = "11" if n == 1 else "0" * ((1 << n) - 4) + "1000"
    else:
        # Complemented parity, omitting the last input at even arities.
        steps = "".join(
            str((1 + (r >> (1 - n % 2)).bit_count()) % 2) for r in range(1 << n)
        )
    return _size_table(n), steps
