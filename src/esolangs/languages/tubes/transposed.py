"""The n=8 table as a transposed block of junctions: 22 by 24 cells, any table.

Heading right is the one heading whose straight exit comes first in the page's
order (right, down, left, up), so a three-arm ``╤╦╧╩`` passes a 0 straight on
and turns a 3 up or down, single or double.  The setup run ``▶◉◉◉═◉`` leaves a
3 marker at memory (0, 0) and a 1 at (1, 0); its up and down neighbours stay 0.

Down the margin the three climbed inputs (weights 4, 2, 1) each lay 1s up a
memory column or go round, and the selection column descends them, turning
right into the junction row the climbed inputs chose.  The four plain inputs
move the memory pointer along memory row 2 first, one rightward (weight 2) and
three leftward (8, 4, 1) in a U under the block, so the pointer lands on the
marker in the block column the plain inputs chose.  There the junction turns,
up on the code row's parity equal to one answer, double when the other is 0.

Lane rows between the junction rows run right (``┼`` passes 0 and 3 from every
side) to an adder on the odd lanes and a collector ``┤`` that splits by
parity, into the top end (own answer 1) or the bottom one (own answer 0).  Both
read the last input in column 21, one cell right of where the lane left memory:
a 0 prints the end's own answer, a 1 the X1 cell, which holds a 1 only where the
double exit left the pointer.
"""

from __future__ import annotations

#: The plain inputs' weights in reading order: one rightward, three leftward.
_RIGHT, _LEFT = 2, (8, 4, 1)
#: By (turns up, is double): the junction cell.
_JUNCTION = {(1, 0): "╧", (1, 1): "╩", (0, 0): "╤", (0, 1): "╦"}


def _plain_bits(column: int) -> list[int]:
    """Return inputs 0..3 that land the pointer in block ``column``.

    The column is the sum of the weights of the inputs that are 0.
    """
    rest, bit = column, {}
    for weight in (8, 4, 2, 1):
        zero = rest >= weight
        rest -= weight * zero
        bit[weight] = 1 - zero
    return [bit[weight] for weight in (_RIGHT, *_LEFT)]


def transposed(table: str) -> str | None:
    """Draw an n=8 ``table`` as the transposed block; None at any other arity."""
    if len(table) != 256:
        return None
    canvas: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str, dx: int = 1, dy: int = 0) -> None:
        for i, char in enumerate(text):
            if char != " ":
                canvas[x + i * dx, y + i * dy] = char

    left, width, rows = 3, 16, 8
    adder, collector = left + width, left + width + 1
    # Lane rows, junction rows between them.
    for lane in range(rows + 1):
        y = 2 + 2 * lane
        put(left, y, "┼" * width)
        canvas[2, y] = "│"
        canvas[adder, y] = "◉" if lane % 2 else "─"
        canvas[collector, y] = "┤"
    for row in range(rows):
        y = 3 + 2 * row
        canvas[2, y] = "╠"
        canvas[collector, y] = "│"
        climbed = [row >> 2 & 1, row >> 1 & 1, row & 1]
        for column in range(width):
            at = 2 * int("".join(map(str, _plain_bits(column) + climbed)), 2)
            zero, one = int(table[at]), int(table[at + 1])
            double = 1 - one
            up = row % 2 == double ^ (1 - zero)
            canvas[left + column, y] = _JUNCTION[up, double]
    # The selection column's top, the climbs (x=1) and their detours (x=0).
    put(1, 0, "┌┐")
    canvas[2, 1] = "║"
    y = 20
    for weight in (4, 2, 1):
        climb = "◇╢◉" + "║◉" * (weight - 1) + "┤"
        put(1, y, climb, 0, -1)
        put(0, y, " └◉" + "│" * (2 * weight - 2) + "┌", 0, -1)
        y -= len(climb)
    put(1, 21, "║║╙", 0, 1)
    # The ends: top (own answer 1), bottom (own answer 0).
    put(20, 1, "╔┘")
    put(21, 0, "┐═◇◉┬◆▷", -1)
    put(17, 1, "╘◆▷")
    put(20, 19, "╚┐")
    put(21, 20, "┘─═◇┴◆▷", -1)
    put(17, 19, "╔◆▷")
    # Setup: (0, 0) += 3, (1, 0) += 1, then on to the plain inputs.
    put(2, 19, "▶◉◉◉═◉╗")
    put(8, 20, "╝═══╔", -1)
    canvas[4, 21] = "└"
    # The rightward plain input on row 21, its detour above.
    put(5, 21, "────◇┴─┴" + "─" * 8 + "┐")
    put(10, 20, "╒═┐")
    put(21, 22, "│┘", 0, 1)
    # The leftward plain inputs on row 23, their detours on row 22.
    x = 20
    for weight in _LEFT:
        put(x, 23, "◇╧" + "═" * (weight - 1) + "┴", -1)
        put(x, 22, " ┐" + "─" * (weight - 1) + "┌", -1)
        x -= weight + 2
    right = max(at[0] for at in canvas) + 1
    bottom = max(at[1] for at in canvas) + 1
    return "\n".join(
        "".join(canvas.get((x, y), " ") for x in range(right)).rstrip()
        for y in range(bottom)
    )
