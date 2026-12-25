"""The simplest Hot generator: ``AA0`` reads a bit and keeps one of two subtrees."""


def plain(table: str) -> str:
    if len(table) == 1:
        return "DDC" if table == "1" else "DCC"
    half = len(table) // 2
    return f"AA0({plain(table[half:])})({plain(table[:half])})"


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "shared subtrees": ("_alike", lambda _zero, _one: False),
    "lookup": ("lookup", None),
    "eight rows in three atoms": ("_BLOCKS", (2,)),
    "signed weights": ("signed_sums", ()),
    "state walk": ("_walk", None),
}
