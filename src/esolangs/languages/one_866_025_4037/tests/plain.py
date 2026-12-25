"""The least 1-866-025-4037 program, and the optimizations over it."""


def plain(table: str) -> str:
    """A read a node, its 1 half first, down to a bare bit a row."""
    if len(table) == 1:
        return table
    half = len(table) // 2
    return "``?" + plain(table[half:]) + plain(table[:half])


def _all_distinct(table: str) -> list[range]:
    return [range(1 << depth) for depth in range(len(table).bit_length())]


ROUTES = {
    "constants": ("_constant", ""),
    "ignored inputs": ("subtree_ids", _all_distinct),
    "four-row leaves": ("_coded", ""),
    "signed weights": ("signed_lookups", []),
    "state walk": ("_walked", ""),
    "repeated step": ("_repeated", ...),
}
