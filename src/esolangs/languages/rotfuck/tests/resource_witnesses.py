"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import second_last_zero


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    tables: tuple[str, ...] = ()
    tables += (second_last_zero(n),)
    if n == 5:
        # The largest step claim of every table with a zero half.
        tables += ("0" * 17 + "1" * 11 + "0" * 4,)
    return tables
