"""The simplest FALSE generator: the answers on the stack, picked by the row."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    return " ".join(reversed(table)) + " 0" + " 2*^48-+" * n + "O."


ROUTES = {
    "shared tree": ("_shared", None),
    "formula": ("_expression", None),
    "chunk lookup": ("_lookup", None),
    "counts": ("_symmetric", None),
    "split": ("split_chains", ()),
    "state walk": ("machine", None),
}
