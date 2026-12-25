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
        return f"(!{x}&{zero}|{x}&{one})"

    names = ascii_lowercase[: len(table).bit_length() - 1]
    return "!x={\nx&$0\n$1\n}\n" + f"0&{names}|{tree(table, names)[1:-1]}"


ROUTES = {
    "constants": ("_constant", False),
    "ignored inputs": ("_alike", False),
    "shared subtrees": ("_apl_repeated_expressions", lambda program: program),
    "signed weights": ("signed_sums", ()),
    "shift operators": ("_shifted", lambda *_: []),
    "digit operators": ("_digits", lambda *_: []),
}
