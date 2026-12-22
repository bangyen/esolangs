"""Cyclic pairs balancing each stack's children, then every block kind alike."""

from random import Random

from esolangs import Language


def _join(zero: str, one: str) -> str:
    """Join on the last input, which StackFlow reads first."""
    return "".join(a + b for a, b in zip(zero, one, strict=True))


def _blocks(n: int, low: int) -> str:
    """Every kind of ``low``-input block, equally often, in a seeded order."""
    width = 1 << low
    blocks = [at % (1 << width) for at in range(1 << (n - low))]
    Random(1847).shuffle(blocks)
    # The last row walks the whole table, then reads on into this block.
    last = blocks.index((1 << width) // 2 - 1 if low == 1 else 6)
    blocks[last], blocks[-1] = blocks[-1], blocks[last]
    return "".join(format(block, f"0{width}b") for block in blocks)


def _stored(n: int) -> str:
    """The block table of the layout that ships shortest."""
    language = Language("StackFlow")
    return min(
        (_blocks(n, low) for low in (1, 2, 3)),
        key=lambda table: len(language.generate(table).source),
    )


def resource_tables(n: int) -> tuple[str, ...]:
    return (_stored(n),) if n >= 6 else (cyclic(n),)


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
