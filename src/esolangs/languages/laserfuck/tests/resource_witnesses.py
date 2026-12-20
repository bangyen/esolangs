"""Named witnesses for the generated resource bounds."""

from esolangs.languages.laserfuck.proof_formulas import crossing
from tests.proofs._witnesses import _laserfuck_worst
from tests.proofs.deep.execution import _dense
from tests.support.witness_tables import parity as _parity


def _spread_prefix(index: int, depth: int) -> int:
    reversed_bits = int(f"{index:0{depth}b}"[::-1], 2)
    return ((1 << depth) - 1) ^ reversed_bits


def spread_table(
    n: int, ones: int, *, merge_pair: bool = False, gray_suffix: bool = False
) -> str:
    """Spread positives over every available prefix and include the last row."""
    depth = (ones - 1).bit_length()
    tail = n - depth
    rows = ["0"] * (1 << n)
    for index in range(ones):
        prefix = _spread_prefix(index, depth)
        suffix = ((1 << tail) - 1) ^ ((prefix.bit_count() ^ depth) & 1)
        if gray_suffix and index:
            suffix = (prefix ^ (prefix >> 1)) & ((1 << tail) - 1)
        row = (prefix << tail) | suffix
        if merge_pair and index == ones - 1:
            # Put the last two sibling prefixes under one parent one level deeper.
            row ^= (1 << tail) | (1 << (tail - 1))
        rows[row] = "1"
    return "".join(rows)


def diverse_spread_table(n: int, ones: int) -> str:
    """Keep the full spread tree while making the shared bands wider."""
    depth = (ones - 1).bit_length()
    tail = n - depth
    mask = (1 << tail) - 1
    group_bits = depth - (n // 2 + 2)
    rows = ["0"] * (1 << n)
    for index in range(ones):
        prefix = _spread_prefix(index, depth)
        if n < 19:
            # Mix neighbouring sibling pairs, retaining different suffixes.
            pair = prefix >> 1
            digits = 3 * pair ^ (pair >> (tail - 1))
            digit = digits >> ((prefix & 1) * (tail - 1))
        else:
            # Each group encodes its own index across its odd prefix slots.
            group = prefix >> group_bits
            slot = (prefix & ((1 << group_bits) - 1)) >> 1
            digit = group >> (slot * (tail - 1))
        suffix = (digit << 1) & mask
        # Opposite prefix parities must still give different suffixes.
        suffix |= (suffix.bit_count() ^ prefix.bit_count() ^ n) & 1
        rows[(prefix << tail) | (suffix if index else mask)] = "1"
    return "".join(rows)


#: Two-one tables shipping the snaked lookup at its workspace maximum
#: (exhaustive at n=3, 4; n=5, 6 two-one sweeps).
_SNAKED_PEAK = {
    3: "00010010",
    4: "0000000000100001",
    5: "00000000000000100000000000000001",
    6: "1" + "0" * 36 + "1" + "0" * 26,
}


def _last_row(n: int) -> str:
    """One-hot on the last row: the plain lookup's largest area."""
    return "0" * ((1 << n) - 1) + "1"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    peak = (_SNAKED_PEAK[n],) if n in _SNAKED_PEAK else ()
    base = (*_laserfuck_worst(n), *peak) if n < 5 else peak
    # The first holds n = 3's execution maximum.
    return (*(("00001001",) if n == 3 else ()), *base, _last_row(n))


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    if n < 5:
        return None
    width = 1 << n
    rows = (_parity(n), _dense(n), "0" * width, "1" * width, *_laserfuck_worst(n))
    rows += (_last_row(n),)
    if n == 5:
        # Two collapsed pairs under one eight-row subtree. All other tests survive.
        rows += (_parity(4) + _parity(3) + "00010010", _parity(n)[::-1])
    if n in _SNAKED_PEAK:
        rows += (_SNAKED_PEAK[n],)
    if n == 8:
        # The slowest and the widest program over a climb, at their bounds.
        rows += (
            "0" * 252 + "1001",
            f"{0x8BFBE09E5B72E6328BFBE09E5B72E632C0DF7A24F4D9ED0AC0DF7A24F4D9ED0A:0256b}",
        )
    if n == 6:
        # Replace the first pair of every quarter, keeping their defects distinct.
        clean = _parity(3)
        inverted = clean.translate(str.maketrans("01", "10"))
        witness = "".join(
            tile + _parity(2) + outer
            for tile, outer in zip(
                ("0001", "1101", "1110", "0111"),
                (clean, inverted, inverted, inverted),
                strict=True,
            )
        )
        return (*rows, witness)
    if n < 7:
        return rows
    first = crossing(n)
    rows += (spread_table(n, first - 1), spread_table(n, first))
    if n in (7, 8):
        rows += (spread_table(n, first, gray_suffix=True),)
    elif n >= 9:
        rows += (diverse_spread_table(n, first),)
    if n == 7:
        # Ones at rows 16 and 54: the narrow snake ships it and the beam's
        # row and column bits reach the two-one workspace ceiling (546).
        pair = "".join("1" if row in (16, 54) else "0" for row in range(1 << n))
        rows += (spread_table(n, first, merge_pair=True), pair)
    return rows
