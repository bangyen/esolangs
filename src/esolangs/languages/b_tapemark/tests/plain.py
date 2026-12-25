r"""The simplest B-tapemark generator: a full decision tree with a halt a leaf.

A node runs west: it leaves ``%`` and ``\`` on the blank grid, reads an input
above the ``\``, and turns south through ``0``.  A 0 swaps onto the ``\``, whose
turn east meets the ``%`` that swaps back; a 1 goes on south.  The ``|`` then
move to cells no node on the path has marked.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    cells: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str) -> None:
        cells.update(((x + i, y), char) for i, char in enumerate(text))

    def draw(entries: str, top: int, lane: int) -> tuple[int, int]:
        """Draw a subtree from row ``top``; return its entry row and the row below."""
        if len(entries) == 1:
            put(5, top, "!" + entries)
            return top, top + 1
        half = len(entries) // 2
        zero, top = draw(entries[:half], top, lane - 1)
        put(0, top, "/\\")
        put(0, top + 1, "0-||")
        put(0, top + 2, "||")
        put(0, top + 3, "|\\\\*|%*")
        put(0, top + 4, "|")
        put(0, top + 5, "\\")
        # A lane east of the subtrees takes each branch to its entry.
        put(lane, zero, "\\")
        put(lane, top + 1, "/")
        put(lane, top + 5, "\\")
        one, below = draw(entries[half:], top + 6, lane - 1)
        put(lane, one, "/")
        return top + 3, below

    entry, height = draw(table, 0, n + 6)
    put(n + 7, entry, "<")
    return "\n".join(
        "".join(cells.get((x, y), " ") for x in range(n + 8)).rstrip()
        for y in range(height)
    )


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "in-place lookup": ("placed", None),
    "fold over the first input": ("in_place._fold", None),
    "stack in two columns": ("in_place._COLUMNS", 1),
    "state walk": ("walks", ()),
}
