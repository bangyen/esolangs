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
    if n in _HEX:
        # Exact maxima 1243, 2511, 5053, 10155 at n=7..10: parity with
        # 5, 7, 10, 13 constant leaf pairs; the shared route ties the tree.
        tables += (format(int(_HEX[n], 16), f"0{1 << n}b"),)
    return tables


_HEX = {
    7: "9669699646699e696996619669d96964",
    8: "2696699696696496966969969669e996699696b996699e966996869696696979",
    9: (
        "9669699696696992966996796996966969966962699696696996696d19966996"
        "6996466969969669d69696696e696996d9699669966969966996969296696996"
    ),
    10: (
        "9669699669969669966969966916699669966e696996966969969669699669e9"
        "69969661966969966996966996199669699696699669699696696996696b6996"
        "69969669869669966d6969966996966996696996699696696996966994696996"
        "6996966969626996966979699669699669964669699696699269699696696996"
    ),
}
