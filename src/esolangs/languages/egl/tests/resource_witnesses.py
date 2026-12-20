"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.support.witness_tables import second_last_zero


def _named_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    half = 1 << (n - 1)
    # A zero in each half: the most ones a table without a constant half has.
    split = ("1" * (half - 1) + "0" + "1" * (half - 2) + "01",) if n >= 2 else ()
    # A constant half folds from n=5; parity keeps every live input.
    fold = ("0" * half + "".join(str(i.bit_count() & 1) for i in range(half)),)
    return ("10" + "1" * ((1 << n) - 2), *split, *fold)


def _worst_pairs(n: int) -> str:
    """Rows in pairs, in the counts no decoder suits; the last decodes deepest."""
    q = 1 << (n - 3)
    small = {4: ((0, 0, 1, 6), "10"), 5: ((0, 6, 9, 0), "01")}
    counts, last = small.get(n, ((q, q, q, q - 1), "10"))
    pairs = [
        pair
        for pair, count in zip(("00", "01", "10", "11"), counts, strict=True)
        for _ in range(count)
    ]
    Random(1847).shuffle(pairs)
    return "".join(pairs) + last


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    tables: tuple[str, ...] = ()
    tables += (second_last_zero(n),)
    tables += _named_witnesses(n)
    if n >= 4:
        tables += (_worst_pairs(n),)
    return tables
