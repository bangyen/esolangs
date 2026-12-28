"""The simplest Piet generator: a strip that pushes the table in pairs of rows.

The pairs are pushed last first, the row number of all inputs but the last rolls
its pair up, and dividing it by one or two, as the last input says, leaves its bit.
"""

from esolangs.languages.piet.generator.lanes import _entries
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK, COLOURS

PUSH, ADD, SUBTRACT, DIVIDE = (0, 1), (1, 0), (1, 1), (2, 0)
MODULO, DUPLICATE, ROLL, READ, PRINT = (2, 1), (4, 0), (4, 1), (4, 2), (5, 1)


def plain(table: str) -> Raster:
    n = len(table).bit_length() - 1
    # Row q of a pair coded e is e // (q + 1) % 2.
    code = {"10": 1, "01": 2, "11": 3, "00": 4}
    pairs = [code[table[at : at + 2]] for at in range(0, len(table), 2)]
    commands = [(PUSH, pair) for pair in reversed(pairs)]
    if n > 1:
        commands.append((READ, 1))
        commands += [(DUPLICATE, 1), (READ, 1), (ADD, 1), (ADD, 1)] * (n - 2)
        # roll(row + 1, row) brings pair ``row`` up from depth row + 1.
        commands += [(PUSH, 1), (ADD, 1), (DUPLICATE, 1), (PUSH, 1), (SUBTRACT, 1)]
        commands.append((ROLL, 1))
    commands += [(READ, 1), (PUSH, 1), (ADD, 1), (DIVIDE, 1)]
    commands += [(PUSH, 2), (MODULO, 1), (PRINT, 1)]
    colours = {place: pixel for pixel, place in COLOURS.items()}
    (hue, light), rows = COLOURS[255, 192, 192], ([], [])
    for (turn, shade), size in commands:
        colour = colours[hue, light]
        rows[0].extend([colour] * ((size + 1) // 2))
        rows[1].extend([colour] * (size // 2) + [BLACK] * (size % 2))
        hue, light = (hue + turn) % 6, (light + shade) % 3
    # The halt: an L with no way out.
    rows[1].pop()
    rows[1].extend([colours[hue, light]] * 2)
    rows[0].append(colours[hue, light])
    return Raster(tuple(map(tuple, rows)))


def _pushed(pairs: list[int]) -> list[object]:
    """Every pair pushed, repeated or not."""
    return [step for pair in pairs for step in _entries([pair])]


ROUTES = {
    # A constant ignores every input.
    "ignored inputs": ("operations.essential_inputs", lambda _, n: list(range(n))),
    "sum threshold": ("operations._threshold", ()),
    "repeating sums": ("operations._repeated", ()),
    "lanes": ("laned", None),
    "repeated pairs": ("lanes._entries", _pushed),
    "state walk": ("ringed", None),
}
