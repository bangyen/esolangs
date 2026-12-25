"""The simplest brainfuck generator: a cell a row, and each input moves the head."""


def plain(table: str) -> str:
    """Lay the rows out right to left of the head, an empty cell beside each.

    A digit less 48 is its bit, and a 1 passes half of the rows left.
    """
    code = ">>".join("+" * int(answer) for answer in reversed(table)) + ">"
    while len(table) > 1:
        code += ",>>++++++[<<-------->>-]<<[-" + "<" * len(table) + "]"
        table = table[::2]
    # Print the cell left of the head, its digit counted by the empty one.
    return code.lstrip(">") + "++++++[<++++++++>-]<."


ROUTES: dict[str, tuple[str, object]] = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "two rows a cell": ("_ROWS", 1),
    "raw digits summed": ("_SUMMED", 0),
    "groups of eight": ("_GROUPS", (1,)),
    "weighted sums": ("signed_sums", ()),
    "state walk": ("machine", None),
}
