"""The simplest BFStack generator: a tree that adds the row's answer to a digit."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    def tree(rows: str) -> str:
        if len(rows) == 1:
            return "+" * int(rows)
        half = len(rows) // 2
        # The one arm clears the flag under the input; both end one cell up.
        one, zero = tree(rows[half:]), tree(rows[:half])
        return f">+,{'-' * 48}[<-<{one}>>]<[<{zero}>]<"

    return f">{'+' * 48}{tree(table)}."


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(
            tuple(1 << k for k in reversed(range(n))), table
        ),
    ),
    "byte index": ("_BLOCK_INPUTS", 0),
    "popped codes": ("_popped", None),
    "groups of codes": ("_group_inputs", 0),
    "signed weights": ("signed_lookups", ()),
    "state walk": ("_walk", None),
}
