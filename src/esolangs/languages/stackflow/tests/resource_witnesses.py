"""Cyclic pairs balancing each stack's children, then every block kind alike."""

from random import Random


def _join(zero: str, one: str) -> str:
    """Join on the last input, which StackFlow reads first."""
    return "".join(a + b for a, b in zip(zero, one, strict=True))


def _blocks(n: int) -> str:
    """Every kind of four rows, equally often, in a seeded order."""
    blocks = [at % 16 for at in range(1 << (n - 2))]
    Random(1847).shuffle(blocks)
    # The last row walks the whole table, then reads on into this block.
    last = blocks.index(6)
    blocks[last], blocks[-1] = blocks[-1], blocks[last]
    return "".join(format(block, "04b") for block in blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    return (_blocks(n),) if n >= 6 else (cyclic(n),)


def cyclic(n: int) -> str:
    """Fill the last complete mask layer, then give every higher slot its own rule."""
    if n < 3:
        return "01" if n == 1 else "0110"
    rows, names, positions = 2, 2, 1 << (n - 2)
    while (names + 2) ** 2 - 2 <= positions // 2:
        rows *= 2
        names = (names + 2) ** 2 - 2
        positions //= 2
    children = [format(i, f"0{rows}b") for i in range(1, names + 1)]
    half = positions // 2
    period = max(names**2, half)

    def parent(i: int) -> str:
        rank = i % period
        shift, left = divmod(rank, names)
        if shift >= names:
            # Six inputs need eight distinct pairs per side of just two masks.
            return _join(children[left], str(shift - names) * rows)
        return _join(children[left], children[(left + shift + 1) % names])

    # Offset the second list if both halves would be identical, so this
    # selector is essential even when a half fills the pair alphabet.
    offset = int(half == period)
    level = [_join(parent(i), parent(half + i + offset)) for i in range(half)]
    while len(level) > 1:
        level = [_join(level[i], level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]
