"""A Trml counter that saturates the singleton height-five states."""

from itertools import chain, islice, product


def counter_omissions(n: int) -> int:
    """First even loss after the tree and weighted share ceilings cross."""
    if n in (28, 29):
        tree_minus_shared_base = 5 * (1 << n) // 8 - 26_610_004
        return 2 * (tree_minus_shared_base // 48 + 1)
    tree_minus_shared_base = 3 * (1 << n) // 4 - 24_190_965
    return 2 * (tree_minus_shared_base // 44 + 1)


def crossing_terms(n: int, _source: str) -> dict[str, int]:
    """Supply the crossing loss used in the scaling and workspace ledger."""
    return {"D": counter_omissions(n)}


# The omitted node counts are zero for two split pairs, one for a single
# unsplit pair, two for opposite constants and three for a constant tile.
_HEIGHT_TWO = (
    ("0101", "0110", "1001", "1010"),
    ("0001", "0010", "0100", "0111", "1000", "1011", "1101", "1110"),
    ("0011", "1100"),
    ("0000", "1111"),
)


def _higher(motifs: tuple[tuple[str, ...], ...], loss: int) -> tuple[str, ...]:
    return tuple(
        left + right
        for cost in range(max(0, loss - len(motifs) + 1), min(loss + 1, len(motifs)))
        for left, right in product(motifs[cost], motifs[loss - cost])
    )


def counter_palettes() -> tuple[
    tuple[tuple[str, ...], ...], tuple[tuple[str, ...], ...]
]:
    """List the loss bands that receive a positive rule credit."""
    height_three = tuple(_higher(_HEIGHT_TWO, loss) for loss in range(6))
    height_four = tuple(_higher(height_three, loss) for loss in range(4))
    return height_three, height_four


def weighted_counter(n: int) -> str:
    """Register every credited height-five subtable in distinct groups."""
    omissions = counter_omissions(n)
    height_three, (clean, single, double, triple) = counter_palettes()
    pairs = len(clean) * len(single)
    pure = [a + b for a, b in product(clean, repeat=2)]
    dirtier = [tile + clean[0] for tile in (*double, *triple)]
    dirtier.extend(
        tile + height_three[0][0] + clean[0]
        for tile in (*height_three[4], *height_three[5])
    )
    spent = (
        2 * pairs
        + 2 * len(double)
        + 3 * len(triple)
        + 4 * len(height_three[4])
        + 5 * len(height_three[5])
    )
    singleton_pairs = (a + b for a, b in product(single, repeat=2) if a != b)
    # At n=29 these pairs run out. Every double already has one clean
    # companion above, leaving the others as fresh cost-two labels.
    double_pairs = (a + b for a, b in product(double, clean[1:]))
    dirtier.extend(
        islice(chain(singleton_pairs, double_pairs), (omissions - spent) // 2)
    )

    if n >= 27:
        # Dirty right halves differ. Spare groups pair clean labels
        # with a different XOR companion in each bank.
        dirty_halves = [a + b for a, b in product(single, clean)]
        dirty_halves.extend(tile[16:] + tile[:16] for tile in dirty_halves[:])
        dirty_halves.extend(dirtier)
        groups = 1 << (n - 6)
        if n >= 28:
            return "".join(
                pure[index]
                + (
                    dirty_halves[i]
                    if i < len(dirty_halves)
                    else pure[index ^ (bank + 1)]
                )
                for i in range(groups)
                for bank, index in (divmod(i, len(pure)),)
            )
        # Overflow fits on the left after every clean label appears.
        overflow = len(dirty_halves) - groups
        return "".join(
            (
                pure[i % len(pure)]
                if i < groups - overflow
                else dirty_halves[i + overflow]
            )
            + dirty_halves[i]
            for i in range(groups)
        )

    left_halves = pure + dirtier
    return "".join(
        (left_halves[i] if i < len(left_halves) else left_halves[0])
        + (
            single[dirty] + clean[companion]
            if side == 0
            else clean[companion] + single[dirty]
        )
        for i in range(2 * pairs)
        for side, index in (divmod(i, pairs),)
        for dirty, companion in (divmod(index, len(clean)),)
    )
