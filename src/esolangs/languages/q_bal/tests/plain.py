"""The simplest Q-BAL generator: the table as one integer, shifted by the row."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    row = "+".join(["in\\" + str(1 << k) for k in range(n - 1, 0, -1)] + ["in"])
    return f"{int(table[::-1], 2)}/2^({row})|2->out"


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << k for k in reversed(range(n))), table)


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("input_weights", _every_input),
    "weighted sums": ("signed_lookups", []),
    "string table": ("_packed", ...),
    "state walk": ("walked", None),
}
