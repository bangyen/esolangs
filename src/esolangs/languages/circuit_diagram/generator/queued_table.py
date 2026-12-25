"""The step that reads a lookup wire as a queue, four entries for one.

The wire is ``[p, p, p, q | entries]``.  A step takes the four entries in
front and appends the one ``p`` and ``q`` choose, so a quarter as many steps
as entries read two inputs.  Functions of four calls repeat it: three rows for
two inputs, where halving takes six for one.

Doubling the wire as ``S[16:] + S`` and splitting it in half leaves the first
eight wires at the end of the upper half and the rest as the lower, with no
label that depends on the width.  That needs 17 wires, so a short wire is
doubled first and its answers follow a second copy.
"""

from __future__ import annotations

from functools import cache
from itertools import product

#: The four entries and the selector: ``~(~a ^ b(p & q) ^ (c + p + p + p + q
#: == 1) ^ (d | p | q))``.  Each of the 16 answer patterns has its own entries.
_CHOICE = (
    "      .~-.-:",
    "    .<  / \\",
    "-4-<  .a .x.",
    "    .-=-</ |",
    "     /  .\\ |",
    "-4--.--.--o.",
)
#: ``M`` stands for the choice, named in one letter.  The selector and the
#: rest print a step before the chosen entry, which the NOT holds back.
_STEP = (
    "-.-n-",
    ".(-16.",
    " .----%..",
    "  .----=->-.",
    ".------=---.",
    ". ..   .",
    " <  .---%. ..",
    "  .       < |",
    "  | .------.|",
    "  |  M-~-:  |",
    "  | .-------.",
    "  .-->-:",
)
#: Replace the wire's first four with a new pair of inputs.
_SELECT = ("-.-n-", ".(-4.", " .---%-:", "---.-:", "   .-:", "   .-:", "-:")
#: Fewest wires a step can take.
_LEAST = 17
#: Fewest inputs drawn: two would leave the last step 16 wires.
QUEUE_INPUTS = 3


def _chosen(entries: tuple[int, ...], p: int, q: int) -> int:
    a, b, c, d = entries
    return a ^ (b & p & q) ^ (c + 3 * p + q == 1) ^ (d | p | q)


_ENTRIES = {
    "".join(str(_chosen(entries, p, q)) for p, q in product((0, 1), repeat=2)): "".join(
        map(str, entries)
    )
    for entries in product((0, 1), repeat=4)
}


def queue_wires(table: str, inputs: int) -> str:
    """Return the first wire: four unread wires, then the entries.

    The last pair's four entries lie furthest apart.  An odd last input ``s``
    takes entries ``x, y`` followed by the second copy's ``s, s``: ``x`` at 0
    and ``x ^ y ^ 1`` at 1.
    """

    def turned(part: str, height: int) -> str:
        if not height:
            return part
        if height % 2:
            low, high = part[::2], part[1::2]
            other = "".join("10"[a != b] for a, b in zip(low, high, strict=True))
            return turned(low, height - 1) + turned(other, height - 1)
        fours = [_ENTRIES[part[i : i + 4]] for i in range(0, len(part), 4)]
        return "".join(
            turned("".join(four[digit] for four in fours), height - 2)
            for digit in range(4)
        )

    return "0000" + turned(table, inputs)


def _stages(inputs: int) -> tuple[list[tuple[int, bool, bool]], int]:
    """Return each pair's steps, doubling and drop, and the last wire's width.

    A doubled stage's answers follow the second copy.  The last stage reads
    past that; any other would leave a quarter of it, not a multiple of four,
    before its own answers, so the copy is dropped first.
    """
    stages = []
    before = 0
    entries = 1 << inputs
    width = 0
    while entries > 1:
        steps = (before + entries + 3) // 4
        width = 4 + before + entries
        doubled = width - 3 * (steps - 1) < _LEAST
        entries = max(1, entries // 4)
        drop = doubled and entries > 4
        stages.append((steps, doubled, drop))
        before = width if doubled and not drop else 0
        width = (2 if doubled else 1) * width - 3 * steps
    return stages, width


class _Page:
    """The cells of a selection, and the corner where the wire waits."""

    def __init__(self, room: int) -> None:
        self.cells: dict[tuple[int, int], str] = {}
        self.room = room
        self.row = self.column = 0

    def put(self, row: int, column: int, text: str) -> None:
        for at, char in enumerate(text, column):
            if char != " ":
                self.cells[row, at] = char

    def down(self, char: str = ".") -> None:
        """Lower the corner a row."""
        self.row += 1
        self.put(self.row, self.column, char)

    def back(self, text: str, least: int) -> None:
        """Return the corner to the left so that ``text`` fits after it.

        The run touches no corner above and no gate or corner below but the
        first gate, which it feeds; a spare row clears those above.
        """

        def clear(column: int, end: int) -> bool:
            start = column + 1
            return (
                column < end < self.room
                and start + len(text) <= self.room
                and all(
                    char == "-"
                    or abs(start + at - end) > 1
                    or (char != "." and at and start + at == end)
                    for at, char in enumerate(text)
                )
            )

        def apart(column: int) -> bool:
            above = (self.cells.get((self.row, column + at)) for at in (-1, 0, 1))
            return "." not in above

        def spots() -> list[tuple[int, int]]:
            # The first run back passes under the table's own ports.
            return [
                (column, end)
                for column in range(least if self.row else 2, 6)
                for end in (self.column, self.column + 1, self.column - 1)
                if clear(column, end)
            ]

        while not (found := spots()):
            self.column -= 1
            self.down()
        spot = next((spot for spot in found if apart(spot[0])), None)
        if spot is None:
            self.down()
            spot = found[0]
        column, end = spot
        self.row += 1
        self.put(self.row, column, "." + "-" * (end - column - 1) + ".")
        self.column = column

    def lines(self) -> list[str]:
        rows, columns = (1 + max(axis) for axis in zip(*self.cells, strict=True))
        grid = [[" "] * columns for _ in range(rows)]
        for (row, column), char in self.cells.items():
            grid[row][column] = char
        return ["".join(row).rstrip() for row in grid]


def _selection(
    names: tuple[str, ...],
    repeats: tuple[tuple[int, str], ...],
    used: tuple[int, ...],
    ports: int,
    room: int,
    extra: int,
) -> list[str]:
    """Draw the table's call, ``extra`` dashes long, and each pair's stage."""
    table, _, _, select, *_ = names
    stages, width = _stages(len(used))
    page = _Page(room)
    # A dash on where a corner under this one would be a second output, three
    # where the first stage's copy starts below.
    feed = table + "-" * ((3 if stages[0][2] else used[0] > 0) + extra) + "."
    page.put(0, 2, feed)
    page.column = 1 + len(feed)
    port = 0
    for at, (steps, doubled, drop) in enumerate(stages):
        calls: list[str] = []
        left = steps
        for count, name in reversed(repeats):
            calls += [name] * (left // count)
            left %= count
        final = at == len(stages) - 1
        last = calls.pop() if final else ""
        text = select + (".->-" if doubled else "-") + "-".join(calls)
        text += "--%." if drop else "."
        first = used[2 * at]
        second = used[min(2 * at + 1, len(used) - 1)]
        while port < first:
            page.down()
            page.put(page.row, 0, "-")
            port += 1
        least = 3 if second == first else 2 if final or second - first > 1 else 1
        # A lone input reaches both ports of the selector over three columns,
        # which only a row begun on the left keeps clear of the corners above.
        crowded = page.column + 1 + len(text) > room or page.column < least
        if crowded or second == first:
            if drop:  # the row above the gates carries the wire to drop
                page.back(f"--.{'-' * (len(text) - 6)}.--", least)
                page.down()
            else:
                page.back(text, least)
        row, column = page.row + 1, page.column + 1
        end = column + len(text) - 1
        page.put(row, 0, "-" * column + text)
        # The doubling's other port: from above where the wire also runs on to
        # the drop, from below where the row above may be the corner's run.
        if drop:
            page.put(row - 1, column + 2, "." + "-" * (len(text) - 6) + ".")
        elif doubled:
            page.put(row + 1, column + 2, ".")
        page.row = row
        # Under the last gate; the last stage keeps its corner, where another
        # corner below would be the gate's second output.
        page.column = end if final else end - 1
        page.down("|" if final else ".")
        for _ in range(first + 1, second):
            page.put(page.row, 0, "-")
            page.put(page.row, column - 1, ".")
            page.down("|" if final else ".")
        if second == first:
            page.put(row, column - 3, ".")
            page.put(row + 1, column - 2, "..")
        else:
            page.put(page.row, 0, "-" * (column - 1) + ".")
        port = second + 1
        if final:
            zeros = f"(-{width - 1}."
            row = page.row + 1
            page.put(row, 0, "." + "-" * (end - 1) + ".")
            page.put(row + 1, 0, "|" + zeros)
            page.put(row + 2, 0, f".{last:-<{len(zeros)}}%-:")
            page.row = row + 2
    for _ in range(port, ports):
        page.row += 1
        page.put(page.row, 0, "-")
    return page.lines()


@cache
def queue_frame(
    names: tuple[str, ...], used: tuple[int, ...], ports: int, room: int
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return the step functions, and the selection less its source.

    ``names`` are the table, the choice, the step, the selector and then as
    many repeats as the first pair needs.
    """
    _, choice, step, select, *spare = names

    def define(name: str, *body: str) -> list[str]:
        return ["{" + name, *body, "}"]

    functions = [
        *define(choice, *_CHOICE),
        *define(step, *(row.replace("M", choice) for row in _STEP)),
        *define(select, *_SELECT),
    ]
    repeats = [(1, step)]
    for name in spare:
        times = 2 if len(repeats) == 1 and len(used) % 2 else 4
        functions += define(name, "-n-" + f"{repeats[-1][1]}-" * times + ":")
        repeats.append((times * repeats[-1][0], name))

    pages = (
        _selection(names, tuple(repeats), used, ports, room, extra)
        for extra in range(3)
    )
    top, *rest = min(pages, key=lambda rows: (len(rows), sum(map(len, rows))))
    return tuple(functions), (top[2:], *rest)


def queue_names(inputs: int) -> int:
    """Return how many names a queue takes beside the letters."""
    return 4 + (inputs - 1) // 2
