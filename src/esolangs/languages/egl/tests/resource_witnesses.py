"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import second_last_zero


def _named_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    half = 1 << (n - 1)
    # A zero in each half: the most ones a table without a constant half has.
    split = ("1" * (half - 1) + "0" + "1" * (half - 2) + "01",) if n >= 2 else ()
    # A constant half folds from n=5; parity keeps every live input.
    fold = ("0" * half + "".join(str(i.bit_count() & 1) for i in range(half)),)
    return ("10" + "1" * ((1 << n) - 2), *split, *fold)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    tables: tuple[str, ...] = ()
    tables += (second_last_zero(n),)
    tables += _named_witnesses(n)
    return tables
