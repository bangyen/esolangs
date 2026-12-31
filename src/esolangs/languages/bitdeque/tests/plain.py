"""The simplest Bitdeque generator: a full decision tree of jumps.

The register is set to 1 and a 1 kept at the tail; each input's setter, the last
digit of a ``GOTO``, lands on an ``INVERT`` (0) or the ``INJECT`` after it (1),
and a ``POP`` and ``PUSH`` of the kept 1 set the register back: the inputs go on
the deque's head in order and come off its tail, one a level.
The first leaf of each answer empties the deque, pushes it and jumps to a last
INVERT, which runs off the end; the others jump to it.  Three commands then
clear the register.
"""

from collections.abc import Mapping

from esolangs.generation.decision import DecisionLayers
from esolangs.generation.template import TemplateToken
from esolangs.languages.bitdeque.frame import Jump, loaded


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    tokens: list[TemplateToken] = ["INVERT", "PUSH"]
    for i in range(n):
        tokens += loaded(1 + len(tokens), restore=i < n - 1, kept=True)
    tokens.append("POP")
    load = [f"GOTO {t.stem}$" if isinstance(t, Jump) else str(t) for t in tokens]
    base = len(load)
    commands: list[str] = []
    leaves: dict[str, int] = {}

    def draw(entries: str) -> None:
        here = base + len(commands) + 1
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
            commands.append("POP")
            branch = len(commands)
            commands.append("")
            draw(entries[:half])
            one = leaves.get(entries[half:])
            commands[branch] = f"GOTO {one or base + len(commands) + 1}"
            if one is None:
                draw(entries[half:])

    draw(table)
    if commands[-1] == "GOTO {end}":
        # The last leaf runs off the end by itself.
        commands.pop()
        if commands[-1] == "INVERT":
            commands.pop()
    if "GOTO {end}" in commands:
        # The jumps come with a 1 and land on a last INVERT, so the program
        # runs off its end.
        commands.append("INVERT")
    end = base + len(commands)
    # The register holds the answer: a 1 jumps to the last INVERT, a 0 runs both.
    commands += [f"GOTO {end + 3}", "INVERT", "INVERT"]
    return " ".join(load + commands).format(end=end)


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
