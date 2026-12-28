"""The simplest Trml generator: a rule a row that answers 1, and a default 0.

A dot leads a lone input, which else would match its own answer.
"""

from string import ascii_lowercase


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    lead = "." * (n == 1)
    rules = [f"{lead}{row:0{n}b}:1;" for row, bit in enumerate(table) if bit == "1"]
    default = "".join(f"({name})" for name in ascii_lowercase[:n])
    return f"0;1;{''.join(rules)}{lead}{default}:0;${lead}{'@' * n}"


ROUTES = {
    "bit reorder prepass": ("_orders", lambda _n: []),
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _table, n: [list(range(n))]),
    "tree": ("_tree", ...),
    # The last to be switched off leaves one bit.
    "nodes over three bits": ("_KINDS", "PQ"),
    "nodes over two bits": ("_KINDS", "P"),
    "shared subtrees": ("_repeated", []),
    "state walk": ("machine", None),
}
