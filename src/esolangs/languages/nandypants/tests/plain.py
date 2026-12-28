r"""The simplest Nandypants generator: answers on tape a, stepped by row weights.

Built leftward, a 1 before each answer; a clear bit jumps its step, ``}\`` prints
the answer's bit from the cell after the row's and the 1 past it the other seven.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    cells = "".join("{^{^" if bit == "1" else "{{^" for bit in reversed(table))
    steps = "".join(
        f"/{2 * i + 3}{'}}' * (1 << n - 1 - i)}{2 * i + 3}///////" for i in range(n)
    )
    return "^" + cells + steps + r"}\}v^\\\^\\^\\"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "signed weights": ("signed_sums", ()),
    "banks": ("_banked", None),
    "state walk": ("_walk", None),
    "marker banks": ("_marker", None),
    "saturated row": ("_saturated", None),
    "two phases": ("_TWO_PHASES", False),
    "pulse": ("_PULSE", False),
    "toggled fill": ("_FILL_LOOP", False),
    "walk fill": ("_WALK_FILL", False),
    "truncated row": ("_truncated", None),
}
