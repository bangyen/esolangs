"""Witnesses for the finite source maxima."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Attain the proved maxima through eighteen inputs."""
    size = (
        "10",
        "1110",
        "11101001",
        "1110110110000100",
        "00010010011110111011011100100001",
    )
    if 6 <= n <= 12:
        masks = (1, 2, 3, 4, 6, 7, 8, 9) if n == 6 else range(16)
        blocks = [f"{m:04b}" for m in masks]
        # Cyclic offsets make distinct parents while distributing references
        # evenly. At twelve inputs all 256 ordered eight-row blocks appear.
        offsets = 1 << max(0, n - 8)
        paired = [
            b + blocks[(i + offset) % len(blocks)]
            for offset in range(1, offsets + 1)
            for i, b in enumerate(blocks)
        ]
        if n >= 8:
            paired = [b + paired[(i + 1) % len(paired)] for i, b in enumerate(paired)]
        return ("".join(paired),)
    if 13 <= n <= 20:
        blocks = [f"{value:08b}" for value in range(256)]
        paired = [block + blocks[(i + 1) % 256] for i, block in enumerate(blocks)]
        # Twenty smaller residuals are named first. Give the next 31 exactly
        # two parent edges each; the remaining references use two-char names.
        long_blocks = blocks[31:]
        count = len(long_blocks)
        for j in range((1 << (n - 5)) - 256):
            offset, i = divmod(j, count)
            paired.append(long_blocks[i] + long_blocks[(i + offset + 2) % count])
        return (
            "".join(b + paired[(i + 1) % len(paired)] for i, b in enumerate(paired)),
        )
    return (size[n - 1],) if 1 <= n <= len(size) else ()
