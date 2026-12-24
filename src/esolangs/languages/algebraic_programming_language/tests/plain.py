"""The simplest Algebraic Programming Language generator: a full decision tree.

``0&ab..|`` names every input in order, which reads them.
"""

from string import ascii_lowercase


def plain(table: str) -> str:
    def tree(entries: str, names: str) -> str:
        if not names:
            return entries
        half, x = len(entries) // 2, names[0]
        zero, one = tree(entries[:half], names[1:]), tree(entries[half:], names[1:])
        return f"({x}&{one}|(1-{x})&{zero})"

    names = ascii_lowercase[: len(table).bit_length() - 1]
    return f"0&{names}|{tree(table, names)}"


ROUTES = {
    "mask lookup": ("lookup_size", 10**7),
    "repeated expressions": ("_apl_repeated_expressions", None),
    "complement": ("_complemented", None),
    "signed weights": ("signed_sums", ()),
    "split": ("split_tables", ()),
    "state walk": ("machine", None),
}
