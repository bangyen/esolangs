"""The simplest Tubes generator: a full decision tree of movers.

A 0 leaves the tee east and a 1 south, down to its own subtree.  A leaf turns
the last input, still in the cell, into the answer.
"""


def plain(table: str) -> str:
    rows: list[str] = []

    def draw(entries: str, left: str, below: str) -> None:
        """Draw a subtree after ``left``; ``below`` continues it on later rows."""
        if len(entries) == 1:
            # The rows alternate: the last input is 0 on even ones.
            steps = (int(entries) - len(rows)) % 2 * (1 if len(rows) % 2 == 0 else 3)
            rows.append(left + "◉" * steps + "◆▷")
            return
        half = len(entries) // 2
        draw(entries[:half], left + "◇┬", below + " │")
        draw(entries[half:], below + " └", below + "  ")

    draw(table, "▶", " ")
    return "\n".join(rows)


ROUTES = {
    "symmetric weights": ("symmetric_lookup", None),
    "signed weights": ("signed_sums", []),
    "diagram": ("_diagram", None),
    "plane": ("_plane", None),
    "split": ("split_lookups", ()),
    "state walk": ("machine", None),
    "paired walk": ("paired_walk", None),
}
