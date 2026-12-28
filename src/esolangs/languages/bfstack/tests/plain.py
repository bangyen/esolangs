"""The simplest BFStack generator: a tree that adds the row's answer to a digit."""


def plain(table: str) -> str:
    def tree(rows: str) -> str:
        if len(rows) == 1:
            return "+" * int(rows)
        half = len(rows) // 2
        # The one arm clears the flag under the input; both end one cell up.
        one, zero = tree(rows[half:]), tree(rows[:half])
        return f">+,{'-' * 48}[<-<{one}>>]<[<{zero}>]<"

    return f">{'+' * 48}{tree(table)}."


def _ladder(cycle: str, offset: int) -> str:
    """The decoder before the two-way one: a level for each of the five places."""
    levels = "]".join(f"<+++[[-]{'+' * int(bit)}>]--->" for bit in reversed(cycle))
    return f"{'+' * offset}{'[-' * (len(cycle) - 1)}{levels}<<{'+' * 48}."


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "byte index": ("_BLOCK_INPUTS", 0),
    "popped codes": ("_popped", None),
    "groups of codes": ("_group_inputs", 0),
    "signed weights": ("signed_lookups", ()),
    "state walk": ("_walk", None),
    "shared loop read": ("_shared", None),
    "two-way decoder": ("_answered", _ladder),
    "leaf inputs looped": ("_LEAVES_LOOPED", (False,)),
}
