"""The simplest Painfuck generator: a full decision tree of loops.

A 1 enters the loop, whose every path halts, so only a 0 reaches its end.
"""

CYCLES = "pevkjzwr", "yuctsobqihald"


def plain(table: str) -> str:
    def tree(entries: str) -> str:
        if len(entries) == 1:
            return "z" + "ps" * int(entries) + "oe"
        half = len(entries) // 2
        return "ia" + tree(entries[half:]) + "b" + tree(entries[:half])

    code = ""
    for k, command in enumerate(tree(table)):
        cycle = next(cycle for cycle in CYCLES if command in cycle)
        code += cycle[(cycle.index(command) - k) % len(cycle)]
    return code


ROUTES = {
    "shared tree": ("_painfuck_ordered", None),
    "zero chain": ("_zero_chain", None),
    "parity sum": ("affine_form", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", []),
    "packed words": ("word_lookup", "s" * 10**5),
    "split": ("split_chains", ()),
    "state walk": ("walk_programs", ()),
    "held walk": ("held_walks", ()),
}
