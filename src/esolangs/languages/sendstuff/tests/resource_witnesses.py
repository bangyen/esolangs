"""Named witnesses for the generated resource bounds."""

from itertools import islice, product

from esolangs.generation.decision import saturated_residual_levels
from tests.proofs._witnesses import _sendstuff_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 3:
        return ()
    return (_sendstuff_worst(n), *((balanced(n),) if n >= 5 else ()))


def balanced(n: int) -> str:
    """Use every function of the widest full layer equally often, in distinct pairs.

    The layer above it is a whole tree, so every name past the 64 most
    referenced has as many references as the layer's width allows.
    """
    depth = next(d for d in range(n) if d + 1 >= 1 << (n - d - 1))
    width = 1 << (n - depth - 1)
    words = [f"{index:0{width}b}" for index in range(1 << width)]
    count, size = 1 << depth, len(words)
    if 2 * count == size:
        return "".join(words)
    return "".join(
        words[i] + words[(i + shift) % size]
        for shift in range(1, count // size + 1)
        for i in range(size)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining Boolean shapes and the existing resource witnesses."""
    other = _other_witnesses(n)
    if n <= 2:
        return (*other, ("10", "0110")[n - 1])
    if n == 3:
        table = "".join(
            str(int((b or not c) if a else b and c))
            for a, b, c in product((False, True), repeat=3)
        )
        return (*other, table)
    if n == 4:
        table = "".join(
            str(int(c ^ b if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (*other, table)
    return (*other, size_witness(n) if n <= 11 else large_size_witness(n))


def size_witness(n: int) -> str:
    """Cover each short label once, then spend surplus edges on wide labels."""
    bottom = ("00", "01", "10", "11")
    if n == 5:
        pairs = sorted(
            ((a, b) for a, b in product(bottom, repeat=2) if a != b),
            key=lambda pair: -sum(bits[0] == bits[1] for bits in pair),
        )
        return "".join(a + b for a, b in pairs[:8])
    four_rows = [a + b for a, b in product(bottom, repeat=2)]
    constants = ("0000", "1111")
    if n == 11:
        return "".join(a + b for a, b in product(four_rows, repeat=2))
    nonconstant = [table for table in four_rows if table not in constants]
    wide = [*constants, *nonconstant[6:]]
    if n == 10:
        # Establish the six short numeric names using one wide constant.
        pairs = dict.fromkeys(constants[0] + b for b in nonconstant[:6])
    else:
        cover = zip(four_rows[::2], four_rows[1::2], strict=True)
        pairs = dict.fromkeys(a + b for a, b in cover)
    pairs.update(dict.fromkeys(a + b for a, b in product(wide, repeat=2) if a != b))
    if n == 10:
        pairs.update(
            dict.fromkeys(
                a + b
                for a, b in product(four_rows, repeat=2)
                if (a in wide) != (b in wide)
            )
        )
    return "".join(list(pairs)[: 1 << (n - 3)])


def large_size_witness(n: int) -> str:
    """Enumerate the saturated layer, with widest references at its boundary."""
    saturated = saturated_residual_levels(n)
    width = 1 << saturated
    count = 1 << width
    parents = 1 << (n - saturated - 1)
    words = [f"{index:0{width}b}" for index in range(count)]
    first = 2 + sum((1 << (1 << arity)) - 2 for arity in range(1, saturated))
    constant_width = 1 + len(str(n - saturated))
    widest = max(constant_width, len(str(first + count - 3)))
    wide = [
        word
        for index, word in enumerate(words)
        if (constant_width if index in (0, count - 1) else len(str(first + index - 1)))
        == widest
    ]
    if n == 19:
        # A wide constant introduces every narrow name without a narrow
        # pair. The 2,666 mixed pairs cover them and fill the wide-pair gap.
        wide_set = set(wide)
        narrow = [word for word in words if word not in wide_set]
        pairs = dict.fromkeys(words[0] + word for word in narrow)
        pairs.update(dict.fromkeys(a + b for a, b in product(wide, repeat=2) if a != b))
        extra = (
            pair
            for short in narrow
            for long in wide
            for pair in (short + long, long + short)
            if pair not in pairs
        )
    else:
        # A matching introduces every name in ordinal order. All later
        # pairs can use two wide names: their pair counts exceed the
        # respective parent caps (2**14, 2**31 and 2**56).
        matching = zip(words[::2], words[1::2], strict=True)
        pairs = dict.fromkeys(a + b for a, b in matching)
        extra = (a + b for a in wide for b in wide if a != b and a + b not in pairs)
    pairs.update(dict.fromkeys(islice(extra, parents - len(pairs))))
    assert len(pairs) == parents
    return "".join(pairs)
