"""The simplest O(T) Thue generator found: each input halves the table."""

from itertools import product


def plain(table: str) -> str:
    """Keep one entry of each pair a read; the last one left is printed.

    Pairs differ in the row's lowest bit and the first input is its highest,
    so entries stand in bit-reversed order.
    """
    n = len(table).bit_length() - 1
    rules = ["LRaE::=~0", "LRbE::=~1", "M::=:::", "aR::=Ra", "bR::=Rb"]
    for x, y in product("ab", repeat=2):
        rules += [f"LR{x}{y}::=LM{x}{y}", f"0{x}{y}::={x}0", f"1{x}{y}::={y}1"]
    rows = (int(f"{row:0{n}b}"[::-1], 2) for row in range(len(table)))
    entries = "".join("ab"[int(table[row])] for row in rows)
    return "\n".join([*rules, "0E::=RE", "1E::=RE", "::=", f"LR{entries}E"])


ROUTES = {
    "count of ones": ("counted_outputs", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", ()),
    "split lookups": ("split_lookups", ()),
    "xored halves": ("split_tables", ()),
    "repeated block": ("_shared_layout", None),
    "state walk": ("walked", None),
    "constant half": ("_fold_projected", None),
}
