"""The simplest O(T) Thue generator found: each input halves the table."""


def plain(table: str) -> str:
    """Keep one letter of each pair a read; the last one left is printed.

    Pairs differ in the row's lowest bit and the first input is its highest,
    so rows stand in bit-reversed order.
    """
    n = len(table).bit_length() - 1
    rules = ["Ma::=Ia", "Mb::=Ib", "I::=:::", "0a::=a1", "0b::=b1"]
    rules += ["1a::=0", "1b::=0", "La::=~0", "Lb::=~1", "::="]
    rows = (int(f"{row:0{n}b}"[::-1], 2) for row in range(len(table)))
    return "\n".join(
        [*rules, "L" + "M" * n + "".join("ab"[int(table[x])] for x in rows)]
    )


def _every_input(table: str, n: int) -> list[int]:
    del table
    return list(range(n))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "rows a symbol": ("_SIZES", (1,)),
    "state walk": ("walked", None),
    "symmetric tables": ("symmetric", None),
}
