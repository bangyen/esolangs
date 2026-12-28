"""The simplest Bitdeque generator: a full decision tree of jumps.

The inputs go on the deque in order and come off its other end, one a level.
The first leaf of each answer empties the deque, pushes it and jumps to a last
INVERT, which runs off the end; the others jump to it.
"""

from collections.abc import Mapping

from esolangs.generation.decision import DecisionLayers


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    flipped = sum(1 << (n - 1 - i) for i in range(1, n, 2))
    commands: list[str] = []
    leaves: dict[str, int] = {}

    def draw(entries: str) -> None:
        here = 2 * n + len(commands) + 1
        if len(entries) == 1 and entries in leaves:
            commands.extend(["INVERT", f"GOTO {leaves[entries]}"])
        elif len(entries) == 1:
            leaves[entries] = here
            commands.extend(["POP"] * n)
            commands.extend(
                ["PUSH", "INVERT"] if entries == "0" else ["INVERT", "PUSH"]
            )
            commands.append("GOTO {end}")
        else:
            half = len(entries) // 2
            commands.append("EJECT")
            branch = len(commands)
            commands.append("")
            draw(entries[:half])
            one = leaves.get(entries[half:])
            commands[branch] = f"GOTO {one or 2 * n + len(commands) + 1}"
            if one is None:
                draw(entries[half:])

    draw("".join(table[row ^ flipped] for row in range(len(table))))
    if commands[-1] == "GOTO {end}":
        # The last leaf runs off the end by itself.
        commands.pop()
        if commands[-1] == "INVERT":
            commands.pop()
    if "GOTO {end}" in commands:
        # The jumps come with a 1 and land on a last INVERT, so the program
        # runs off its end.
        commands.append("INVERT")
    end = 2 * n + len(commands)
    return " ".join(["$" * 11] * n + commands).format(end=end)


def _unshared(table: str) -> DecisionLayers:
    """Return the full tree: no constant subtree is a leaf, and none repeats."""
    n = len(table).bit_length() - 1
    layers: list[Mapping[int, tuple[int, int]]] = []
    below = [int(answer) for answer in table]
    fresh = 2
    for _ in range(n):
        pairs = list(zip(below[::2], below[1::2], strict=True))
        below = list(range(fresh, fresh + len(pairs)))
        layers.append(dict(zip(below, pairs, strict=True)))
        fresh += len(pairs)
    return DecisionLayers(below[0], tuple(reversed(layers)))


ROUTES = {
    "both ends": ("_ends", lambda _: None),
    "ignored inputs": ("_agree", False),
    "shared subtrees": ("decision_layers", _unshared),
    "word bank": ("bank", None),
    "ten-row words": ("divided", None),
    "landing strip": ("strip", None),
    "state walk": ("machine", None),
}
