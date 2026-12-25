"""The simplest Painfuck generator: a full decision tree of loops.

A 1 enters the loop, whose every path halts, so only a 0 reaches its end.  The
last bit is made the answer in place.
"""

CYCLES = "pevkjzwr", "yuctsobqihald"
IMAGE = {"00": "z", "01": "", "10": "sk", "11": "ph"}


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        if len(entries) == 2:
            return "i" + IMAGE[entries] + "o"
        half = len(entries) // 2
        return "ia" + tree(entries[half:]) + "eb" + tree(entries[:half])

    code = ""
    for k, command in enumerate(tree(table)):
        cycle = next(cycle for cycle in CYCLES if command in cycle)
        code += cycle[(cycle.index(command) - k) % len(cycle)]
    return code


def _apart(table: str) -> list[range]:
    """Number every subtree apart, so none is shared."""
    n = len(table).bit_length() - 1
    return [range(1 << depth) for depth in range(n + 1)]


ROUTES = {
    "constants": ("constant_output", None),
    "shared subtrees": ("subtree_ids", _apart),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "packed words": ("word_lookup", []),
    "filled tape": ("lookup._filled", []),
    "signed weights": ("signed_lookups", []),
    "state walk": ("walk_programs", ()),
}
