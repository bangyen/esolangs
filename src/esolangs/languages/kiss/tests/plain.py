"""The simplest Kiss generator: ``S`` reads a bit and goes on as either argument."""


def plain(table: str) -> str:
    if len(table) == 1:
        return "SK" if table == "1" else "KK"
    half = len(table) // 2
    return f"S({plain(table[:half])})({plain(table[half:])})"


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "shared subtrees": ("_alike", lambda _zero, _one: False),
    "lookup": ("lookup", ...),
    "state walk": ("_walk", None),
}
