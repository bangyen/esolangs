"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the full list on ones and keep a tree with one folded leaf pair."""
    table = parity(n)
    if n == 3:
        return table, "01100001"  # the largest of all three-input programs
    if n < 4:
        return (table,)
    ending_in_one = (
        table if table[-1] == "1" else table.translate(str.maketrans("01", "10"))
    )
    return ending_in_one, table[0] + "0" + table[2:]
