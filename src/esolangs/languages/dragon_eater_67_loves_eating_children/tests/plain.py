"""The simplest !dragon!eater!67!loves!eating!children! generator: a full tree.

``W_i = [M, F, W_i+1]`` holds input i in M; a node runs one half in ``W_i+1`` and
leaves ``W_i = [W_i+1]``, a 1 marks the last queue, and the tail reads the mark
into W_1, S's front.
"""

from esolangs.languages.dragon_eater_67_loves_eating_children.chunks import _steps


def plain(table: str) -> str:
    n = len(table).bit_length() - 1

    def tree(entries: str) -> str:
        half = len(entries) // 2
        if not half:
            return "!" * int(entries)
        zero, one = tree(entries[:half]), tree(entries[half:])
        return f"[,,v{one}^!!.],[,v{zero}^!.],"

    load = "!..v".join(["!v!$^!.v!^."] * n)
    return (
        "!v"
        + load
        + "!"
        + "^." * (n - 1)
        + tree(table)
        # W_1 gets a spare E; a marked L loses it, and the cursor ends in W_1.
        + "!"
        + "v" * (n - 1)
        + "[,!"
        + "^" * (n - 1)
        + ".,^!v"
        + "v" * (n - 1)
        + "]"
        + "^" * (n - 1)
        + ","
    )


def _all_apart(table: str) -> list[list[int]]:
    """Number every subtable apart."""
    n = len(table).bit_length() - 1
    return [list(range(1 << depth)) for depth in range(n + 1)]


def _without(code: str) -> object:
    """The moves of a turn but one."""
    return lambda left, want: [move for move in _steps(left, want) if move[2] != code]


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("chunks.subtree_ids", _all_apart),
    "rewritten chunks": ("chunk_dragon", None),
    "swapped items": ("chunks._steps", _without(";")),
    "doubled items": ("chunks._steps", _without(":")),
    "counted chunk inputs": ("chunks.COUNTED_CHUNKS", False),
    "counted item inputs": ("chunks.COUNTED_ITEMS", False),
    "pooled first chunk": ("chunks.POOLED_ONES", False),
    "more item widths": ("chunks.WIDTHS", (0, 1)),
    "item width race": ("chunks.WIDTHS", (0,)),
    "state walk": ("walk_dragon", None),
}
