"""The simplest Bleh generator: a full decision tree under a lazy selector.

``s`` reads an input and gives the argument it picks, so only that half reads on.
"""

from esolangs.generation.decision import DecisionLayers


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        half = len(entries) // 2
        return f"s({tree(entries[:half])},{tree(entries[half:])})" if half else entries

    return (
        "^:std::io=z;s:x,y=u(z::next(),x,y);"
        f'u:"0",x,_=x:"1",_,x=x;main:=z::debug {tree(table)};'
    )


def _unshared(table: str) -> DecisionLayers:
    """Return the full tree, a node for every subtable."""
    row, layers = list(map(int, table)), []
    while len(row) > 1:
        pairs = zip(row[::2], row[1::2], strict=True)
        layers.append(dict(enumerate(pairs)))
        row = list(layers[-1])
    return DecisionLayers(0, tuple(reversed(layers)))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("_SKIPS", (False,)),
    "shared subtrees": ("decision_layers", _unshared),
    "packed lookup": ("packed", None),
    "seven answers a character": ("_PER", (6,)),
    "state walk": ("machine", None),
    "halving loop": ("looped", None),
}
