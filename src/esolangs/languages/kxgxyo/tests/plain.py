"""The simplest kxgxyo generator: a full decision tree, a leaf for every row."""


def plain(table: str) -> str:
    """Push a -48 for each input, then test each bit: ``a x z <one> r <zero>``.

    A bit stays on top until the node or the leaf below: a node drops it.  A leaf
    prints its digit and spins on it, so the run ends by a repeat.
    """
    n = len(table).bit_length() - 1

    def node(first: int, size: int) -> str:
        if size == 1:
            return f"k {48 + int(table[first])} g y z r"
        drop = "o " if size < len(table) else ""
        one, zero = node(first + size // 2, size // 2), node(first, size // 2)
        return f"{drop}a x z {one} r {zero}"

    return " ".join(["k -48", *["g"] * (n - 1), node(0, len(table))])


def _apart(table: str) -> list[list[int]]:
    """Number every subtree of a level differently, none as a constant."""
    n = len(table).bit_length() - 1
    return [list(range(2, 2 + (1 << depth))) for depth in range(n + 1)]


ROUTES = {
    "ignored inputs": ("subtree_ids", _apart),
    "weighted sums": ("weighted_kxgxyo", None),
    "four rows an entry": ("four_rows", None),
    "eight rows an entry": ("eight_rows", None),
    "sixteen rows an entry": ("sixteen_rows", None),
    "walk": ("walked", None),
}
