"""The simplest Tubes generator: the table in memory, walked to by weight.

Row 0 writes the table right to left, a ``◉`` a 1, and ``╖`` leaves it.  Row 1
runs left: ``◇`` reads a bit, and ``╤`` sends a 1 as many cells left as its
weight, a 0 around it.  Both set their cell to 1, on which ``┬`` goes left.  Then
``╚`` climbs to the table and ``◆`` prints.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    inputs = len(table).bit_length() - 1
    top = "▶" + "═".join("◉" * int(bit) for bit in reversed(table)) + "╖"
    middle, bottom = "▷◆┐┌", "  ╚┘"
    for place in range(inputs):
        width = (1 << place) - 1
        middle += "┬◉" + "═" * width + "╤◇"
        bottom += "└◉" + "─" * width + "┘ "
    middle += "┘"
    # The upper row's end stands over the middle one's.
    over = len(middle) - len(top)
    pad = " " * max(0, -over)
    return "\n".join([" " * over + top, pad + middle, (pad + bottom).rstrip()])


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << i for i in range(n))[::-1], table),
    ),
    "signed weights": ("signed_sums", []),
    "junctions": ("junctions", None),
    "state walk": ("machine", None),
    "transposed junctions": ("transposed", None),
}
