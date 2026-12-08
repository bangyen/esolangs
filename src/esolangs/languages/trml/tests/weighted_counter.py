"""A Trml counter that saturates the singleton height-five states."""

from itertools import chain, islice, product


def counter_omissions(n: int) -> int:
    """First even loss after the tree and shared source sizes cross.

    The shared price is linear in the distinct-subtable counts: a new
    distinct non-equal subtable costs ``4w + 20`` characters at name
    width ``w``, a new distinct equal one ``2w + 12`` (both verified
    against ``shared_trml`` on synthetic tables and on the n = 26
    counter, where a 150,000-tile mixed fill changed the shared size
    by exactly 40 per tile at width five).  A height-five tile whose
    halves are already named therefore costs ``4w + 20`` if its halves
    differ and ``2w + 12`` if they are equal, and contributes its loss
    (the number of constant aligned blocks inside it).  The base
    counter always spends ``_BASE_LOSS``; the fill spends the cheapest
    loss first, because for a fixed loss the shared size is largest
    when the most tiles are used, and the largest shared size pushes
    the crossing to the smallest loss, where the tree is largest.
    Tiles are ordered by shared cost per unit loss, highest first:
    non-equal loss two, non-equal loss three, equal loss two,
    non-equal loss four, five, six, equal loss four, equal loss six.
    The walk reproduces the fitted crossings at n = 26..29 exactly.
    At n >= 36 the palette is exhausted before the crossing, so no
    crossing exists there and the tree cap stays open.
    """
    if n not in range(26, 36):
        raise ValueError(f"no crossing derived for n = {n}")
    for width in (5, 6, 7, 8):
        try:
            loss, takes = _crossing(n, width)
        except ValueError:
            continue
        names = (1 << (n - 5)) + sum(takes) + _NAME_CONSTANT
        if 26 ** (width - 1) < names <= 26**width:
            return loss
    raise ValueError(f"no consistent name width for n = {n}")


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

# Loss always spent by the base counter: the single height-five labels
# (2 * pairs), the double and triple labels, and the two third labels.
_BASE_LOSS = 1_097_400
# Names at n >= 26: 2**(n-5) above-height-five keys, one per fill tile,
# and 1,153,637 low-level keys plus the two constants.  Verified against
# the measured distinct-subtable count at n = 26 (3,296,194 keys).
_NAME_CONSTANT = 1_153_637

# The fill frontier: height-five tiles whose halves are already named,
# as (tile count, loss per tile, halves equal).  Ordered by shared cost
# per unit loss, highest first, so the shared size is largest at every
# loss and the crossing lands at the smallest loss.  Counts are
# products of the palette sizes (clean 256, single 2048, double 6656,
# triple 11776), less the tiles the base already uses.
_SEGMENTS = (
    (7_593_472, 2, False),    # (clean,double), (double,clean[1:]), (single,single)
    (33_280_512, 3, False),   # (clean,triple), (triple,clean[1:]), (single,double)x2
    (2_048, 2, True),         # (single,single) diagonal
    (92_530_176, 4, False),   # (single,triple)x2, (double,double)
    (156_762_112, 5, False),  # (double,triple)x2
    (138_662_400, 6, False),  # (triple,triple)
    (6_656, 4, True),         # (double,double) diagonal
    (11_776, 6, True),        # (triple,triple) diagonal
)


def _base_shared(n: int, width: int) -> int:
    """Shared size at zero loss: (w+5)T/8 + 2n + 2,419,039w + 12,095,916.

    Derived from the distinct-subtable counts, not fitted: at width w
    the shared size is 2n + w + 16 + (3w + 16) * 2 constants +
    (2w + 12) * 352 equal non-last subtables + (4w + 20) * the rest,
    and the rest is 2**(n-5) + 1,153,281 at the base loss; subtracting
    the rate (2w + 10) times the base loss leaves this intercept.
    """
    return (
        (width + 5) * (1 << n) // 8
        + 2 * n
        + 2_419_039 * width
        + 12_095_916
    )


def _crossing(n: int, width: int) -> tuple[int, tuple[int, ...]]:
    """Walk the fill frontier; return (crossing loss, tiles per segment).

    The crossing loss is the first even loss D with shared(D) >=
    tree(D), where tree(D) = 146 + 2T + 2n - 2D and shared(D) is the
    base intercept plus the cost of the fill tiles spent to reach D.
    """
    base = _base_shared(n, width)
    tree0 = 146 + 2 * (1 << n) + 2 * n
    non_eq = 4 * width + 20
    eq = 2 * width + 12
    loss = _BASE_LOSS
    shared = base + (2 * width + 10) * _BASE_LOSS
    takes: list[int] = []
    for count, per_tile, equal in _SEGMENTS:
        cost = eq if equal else non_eq
        gap = (tree0 - 2 * loss) - shared
        if gap <= 0:
            # Already crossed at this segment boundary (every boundary
            # loss is even); the fill stops here.
            takes.extend(0 for _ in range(len(_SEGMENTS) - len(takes)))
            return loss, tuple(takes)
        per = cost + 2 * per_tile
        take = (gap + per - 1) // per
        for candidate in (take, take + 1):
            if candidate <= count:
                reached = loss + per_tile * candidate
                if reached % 2 == 0 and (
                    shared + cost * candidate >= tree0 - 2 * reached
                ):
                    takes.append(candidate)
                    takes.extend(
                        0 for _ in range(len(_SEGMENTS) - len(takes))
                    )
                    return reached, tuple(takes)
        takes.append(count)
        loss += per_tile * count
        shared += cost * count
    raise ValueError(f"palette exhausted before the crossing at n = {n}")


def shared_at_loss(n: int, loss: int) -> int:
    """Shared size of the counter at an achievable loss.

    The loss must be reachable by the fill (base loss plus whole
    segment prefixes); the crossing loss and the previous achievable
    even loss below it both are.
    """
    if n not in range(26, 36):
        raise ValueError(f"no crossing derived for n = {n}")
    for width in (5, 6, 7, 8):
        base = _base_shared(n, width)
        remaining = loss - _BASE_LOSS
        if remaining < 0:
            raise ValueError(f"loss {loss} below the base loss")
        total = base + (2 * width + 10) * _BASE_LOSS
        takes = 0
        for count, per_tile, equal in _SEGMENTS:
            if remaining == 0:
                break
            take = min(count, remaining // per_tile)
            if take < count and remaining != take * per_tile:
                break
            remaining -= take * per_tile
            takes += take
            total += (2 * width + 12 if equal else 4 * width + 20) * take
        if remaining == 0:
            names = (1 << (n - 5)) + takes + _NAME_CONSTANT
            if 26 ** (width - 1) < names <= 26**width:
                return total
    raise ValueError(f"loss {loss} not achievable at n = {n}")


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


def _fill_segments(
    clean: tuple[str, ...],
    single: tuple[str, ...],
    double: tuple[str, ...],
    triple: tuple[str, ...],
) -> tuple[tuple[object, ...], ...]:
    """Tile generators for the fill frontier, in crossing order.

    Within the loss-two segment the singleton pairs come first, then
    the double pairs, then the (clean, double) pairs, so the fill for
    n <= 29 is byte-identical to the old loss-two-only fill.
    """
    return (
        (
            (a + b for a, b in product(single, repeat=2) if a != b),
            (a + b for a, b in product(double, clean[1:])),
            (a + b for a, b in product(clean, double)),
        ),
        (
            (a + b for a, b in product(clean, triple)),
            (a + b for a, b in product(triple, clean[1:])),
            (a + b for a, b in product(single, double)),
            (a + b for a, b in product(double, single)),
        ),
        ((s + s for s in single),),
        (
            (a + b for a, b in product(single, triple)),
            (a + b for a, b in product(triple, single)),
            (a + b for a, b in product(double, repeat=2) if a != b),
        ),
        (
            (a + b for a, b in product(double, triple)),
            (a + b for a, b in product(triple, double)),
        ),
        ((a + b for a, b in product(triple, repeat=2) if a != b),),
        ((d + d for d in double),),
        ((t + t for t in triple),),
    )


def weighted_counter(n: int) -> str:
    """Register every credited height-five subtable in distinct groups."""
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
    assert spent == _BASE_LOSS
    # Spend the fill frontier in crossing order until the loss is met.
    omissions = counter_omissions(n)
    for width in (5, 6, 7, 8):
        try:
            loss, takes = _crossing(n, width)
        except ValueError:
            continue
        if loss != omissions:
            continue
        names = (1 << (n - 5)) + sum(takes) + _NAME_CONSTANT
        if 26 ** (width - 1) < names <= 26**width:
            break
    else:
        raise ValueError(f"no consistent name width for n = {n}")
    for generators, take in zip(
        _fill_segments(clean, single, double, triple), takes, strict=True
    ):
        dirtier.extend(islice(chain(*generators), take))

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
