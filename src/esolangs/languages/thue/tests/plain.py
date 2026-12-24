"""The simplest O(T) Thue generator found: each input halves the table."""


def plain(table: str) -> str:
    """Keep one entry of each pair a read; the last one left is printed.

    Pairs differ in the row's lowest bit and the first input is its highest,
    so entries stand in bit-reversed order.
    """
    n = len(table).bit_length() - 1
    pairs = ("aa", "ab", "ba", "bb")
    rules = ["LRaE::=~0", "LRbE::=~1", *(f"LR{two}::=LM{two}" for two in pairs)]
    rules.append("M::=:::")
    for bit in (0, 1):
        rules += [f"{bit}{two}::={two[bit]}{bit}" for two in pairs]
        rules.append(f"{bit}E::=RE")
    rules += ["aR::=Ra", "bR::=Rb", "::="]
    rows = (int(f"{row:0{n}b}"[::-1], 2) for row in range(len(table)))
    entries = "".join("ab"[int(table[row])] for row in rows)
    return "\n".join([*rules, f"LM{entries}E"])


def _every_input(table: str, n: int) -> list[int]:
    del table
    return list(range(n))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "pair packing": ("_PACK_FROM", 1 << 30),
    "deep packing": ("_LEVEL_SYMBOLS", 0),
    "state walk": ("walked", None),
    "two-number walk": ("walk.paired_walk", None),
}
