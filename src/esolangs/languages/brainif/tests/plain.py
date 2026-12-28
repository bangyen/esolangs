"""The simplest BrainIf generator: a decision tree reading into one cell.

A read overwrites the last digit, whichever it is.  The first leaf of each
answer prints it and leaves; the others jump there.  Printing 0 after reading a
1 counts up a fresh cell.
"""

from collections.abc import Mapping

from esolangs.generation.decision import DecisionLayers


def plain(table: str) -> str:
    lines: list[str] = []
    leaves: dict[str, int] = {}
    climb = ["if 49 move right", *(f"if {value} increment" for value in range(48))]
    endings = {
        "0": [*climb * ("0" in table[1::2]), "if 48 output", "if 48 goto {end}"],
        "1": ["if 48 increment", "if 49 output", "if 49 goto {end}"],
    }

    def draw(entries: str, digit: int) -> None:
        if entries in leaves:
            lines.append(f"if {digit} goto {leaves[entries]}")
        elif len(entries) == 1:
            leaves[entries] = len(lines) + 1
            lines.extend(endings[entries])
        else:
            half = len(entries) // 2
            lines.extend(
                ["if 48 increment", "if 49 input"] if digit else ["if 0 input"]
            )
            if entries[:half] in leaves:
                draw(entries[:half], 48)
                draw(entries[half:], 49)
                return
            branch = len(lines)
            lines.append("")
            draw(entries[:half], 48)
            one = leaves.get(entries[half:])
            lines[branch] = f"if 49 goto {one or len(lines) + 1}"
            if one is None:
                draw(entries[half:], 49)

    draw(table, 0)
    if lines[-1].endswith("{end}"):
        lines.pop()
    end = len(lines) + 1
    if any("{end}" in line for line in lines):
        # A jump needs a line to land on.
        lines.append("if 255 increment")
    return "\n".join(lines).format(end=end)


def _unshared(table: str) -> DecisionLayers:
    """Return the full tree: no subtree above the answers repeats."""
    layers: list[Mapping[int, tuple[int, int]]] = []
    below = [int(answer) for answer in table]
    fresh = 2
    while len(below) > 1:
        pairs = list(zip(below[::2], below[1::2], strict=True))
        below = list(range(fresh, fresh + len(pairs)))
        layers.append(dict(zip(below, pairs, strict=True)))
        fresh += len(pairs)
    return DecisionLayers(below[0], tuple(reversed(layers)))


ROUTES = {
    "ignored inputs": ("_agree", False),
    "shared subtrees": ("decision_layers", _unshared),
    "word bank": ("word_bank", None),
    "repeated jumps": ("bank._repeats", []),
    "kept counts by size": ("bank._kept", lambda n: [(3, min(5, n // 2 - 2))]),
    "state walk": ("walk", None),
    "sparse entries": ("bank._SPARSE", False),
    "chained words": ("bank._CHAINED", False),
    "pairs into the outs": ("bank._INTO_OUTS", False),
}
