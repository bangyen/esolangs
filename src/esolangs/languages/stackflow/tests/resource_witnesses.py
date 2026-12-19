"""Cyclic pairs balancing each continuation stack's child references."""

from random import Random

from esolangs.languages.stackflow.proof_formulas import _packed_size


def _join(zero: str, one: str) -> str:
    """Join on the last input, which StackFlow reads first."""
    return "".join(a + b for a, b in zip(zero, one, strict=True))


def _shared_chunk(n: int) -> str:
    """A seeded table whose first leaf holds one chunk in all four columns.

    At n = 9 the m = 3, c = 2 packing ships; a chunk held by every column
    gets its own stack, whose rows take one more pop: 2n + 5.  The diagram
    splits on the last input, so leaf r is rows r mod 16 and its column j
    rows r + 16j mod 64.
    """
    rng = Random(0)
    bits = [rng.choice("01") for _ in range(1 << n)]
    for j in range(4):
        for k, bit in enumerate("01101001"):
            bits[16 * j + 64 * k] = bit
    return "".join(bits)


def _balanced(n: int) -> str:
    """The cheapest packed layout's longest table, from n=12 (stackflow-size.md).

    Leaf r is rows r mod P.  Column j gives it a 2^m-bit chunk, an affine
    bijection of r cut to its high bits, so every column holds every chunk
    P / 2^(2^m) times; columns 0 and 1 keep the leaves distinct.
    """
    m, c = min(
        ((m, c) for m in (2, 3) for c in range(2, min(6, n - m))),
        key=lambda route: _packed_size(n, *route) or 1 << 62,
    )
    cols, leaves, width = 1 << c, 1 << (n - m - c), 1 << m
    shift = (leaves >> width).bit_length() - 1
    bits = [""] * (1 << n)
    for r in range(leaves):
        for j in range(cols):
            if j == 0:
                chunk = r % (1 << width)
            else:
                a, b = (1, 0) if j == 1 else ((2 * j + 1) * 0x9E37, j * 0x7F4A)
                chunk = (a * r + b) % leaves >> shift
            for i, bit in enumerate(format(chunk, f"0{width}b")):
                bits[r + leaves * (j + cols * i)] = bit
    return "".join(bits)


def resource_tables(n: int) -> tuple[str, ...]:
    extra = (_shared_chunk(n),) if n == 9 else (_balanced(n),) if n >= 12 else ()
    return _cyclic(n) + extra


def _cyclic(n: int) -> tuple[str]:
    """Fill the last complete mask layer, then give every higher slot its own rule."""
    if n < 3:
        return ("01" if n == 1 else "0110",)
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
    return (level[0],)
