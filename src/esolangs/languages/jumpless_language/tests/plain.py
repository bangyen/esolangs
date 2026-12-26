"""The simplest Jumpless Language generator: a cell a one, indexed by the row.

Cell 49 holds the input's place value and cell 48 nothing, both relative, so the
digit read names what to add to the index in cell 1.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    lines = [f"Set {50 + row} 1" for row, entry in enumerate(table) if entry == "1"]
    lines += ["Set 1 50", "Toggle 48", "Toggle 49"]
    held = 0
    for k in reversed(range(n)):
        lines += ["Input 0", f"Set 49 {(1 << k) - held}", "Set 1 ||0"]
        held = 1 << k
    lines += ["Set 2 ||1", "Toggle 2", "Set 3 *48", "Set 3 |2", "Output 3", "Halt"]
    return "\n".join(lines)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << k for k in range(n))[::-1], table),
    ),
    "thirty-two rows a line": ("_windowed", None),
    "signed sums": ("_summed", None),
    "state walk": ("_walked", None),
    "copied steps": ("_repeated", lambda step, times, rest: step * times + rest),
}
