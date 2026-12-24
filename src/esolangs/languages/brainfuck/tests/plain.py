"""The simplest brainfuck generator found: walk to the row's cell."""


def plain(table: str) -> str:
    """Lay the rows out right to left of the head, a blank beside each.

    A ``0`` read leaves 255 where a ``1`` leaves 0, so ``[+<<<<]`` skips half
    of the rows left on a 0, and stops on the blank it lands on.
    """
    code = "".join(">+>" if answer == "1" else ">>" for answer in table)
    while len(table) > 1:
        code += "," + "-" * 49 + "[+" + "<" * len(table) + "]"
        table = table[::2]
    return code + "<" + "+" * 48 + "."


#: What the audit switches off: a name in the generator module, and the value
#: its calls return instead (``None`` stands for a program too long to win).
ROUTES = {
    "flag tree": ("in_input_order", None),
    "lone input": ("copy_input", None),
    "affine": ("parity_lookup", None),
    "counts": ("counted_lookup", None),
    "class counts": ("classed_lookup", ()),
    "table walk": ("lookups", ()),
    "two counters": ("two_counter_lookup", None),
    "split": ("split_chains", ()),
    "state walk": ("walks", ()),
}
