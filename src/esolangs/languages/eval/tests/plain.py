"""The simplest Eval generator: each input drops its weight of the table."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    # A 0 drops the top entries; a 1 reverses, drops the bottom ones and turns back.
    n = len(table).bit_length() - 1
    steps = "".join(f"~^=~?*{';' * (1 << k)}~=~?*" for k in range(n))
    # First onto the left stack, wherever the run starts: the page leaves it open.
    return "`?~~" + "$=" * n + table.replace("1", "`") + steps + "."


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(
            tuple(1 << k for k in reversed(range(n))), table
        ),
    ),
    "signed weights": ("signed_lookups", ()),
    "two rows an entry": ("_paired", None),
    "state walk": ("_walk", None),
}
