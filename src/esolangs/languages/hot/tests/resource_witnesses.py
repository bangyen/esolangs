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
    tables = (ending_in_one, table[0] + "0" + table[2:])
    if n == 4:
        # Exhaustive maximum 141 (formula 147).
        tables += ("0001001001101001",)
    if n == 5:
        # Exact maximum 301 (formula 307).
        tables += ("01101001100101100110010001100111",)
    if n == 6:
        # Exact maximum 609 (formula 627).
        tables += ("1001011001100010011110010110100110010001011010011001011010010100",)
    return tables
