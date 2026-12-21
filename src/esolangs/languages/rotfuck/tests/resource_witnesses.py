"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.support.witness_tables import second_last_zero


def balanced_pairs(n: int) -> str:
    """Rows in pairs, as many of each, which no word paints cheaper.

    The last, 10, is held as 2 and decodes through every guard.
    """
    pairs = ["00", "01", "10", "11"] * (1 << (n - 3))
    pairs.remove("10")
    Random(1847).shuffle(pairs)
    return "".join(pairs) + "10"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    tables: tuple[str, ...] = ()
    tables += (second_last_zero(n),)
    if n == 2:
        tables += ("0100", "1101")
    elif n > 2:
        tables += (balanced_pairs(n),)
    if n == 3:
        # The most -1 cells the cheapest word can hold.
        tables += ("00000111",)
    return tables
