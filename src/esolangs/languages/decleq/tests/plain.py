"""The simplest Decleq generator: a full decision tree of countdowns.

Every input is read and counted down to 1 or 2 first, so one more step jumps on
a 0.  Cell 0 is negative after the entry jump, which makes ``0 0 c`` a jump.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    # The entry jump, the two digits, then a cell an input.
    code: list[object] = [0, 0, 5 + n, 48, 49, *[0] * n]
    for cell in range(5, 5 + n):
        code += [-1, cell, len(code) + 3]
        for _ in range(47):
            code += [cell, cell, len(code) + 3]

    def draw(entries: str, cell: int) -> None:
        if len(entries) == 1:
            code.extend([-2, 3 + int(entries), len(code) + 3, 0, 0, "end"])
            return
        half = len(entries) // 2
        code.extend([cell, cell, 0])
        branch = len(code)
        draw(entries[half:], cell + 1)
        code[branch - 1] = len(code)
        draw(entries[:half], cell + 1)

    draw(table, 5)
    return " ".join(str(len(code) if part == "end" else part) for part in code)


ROUTES = {
    "fall-through parents": ("_owner_family", False),
    "counts": ("counted_outputs", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", []),
    "split": ("split_tables", ()),
    "packed words": ("Lookup.emit", None),
    "state walk": ("_walked", None),
}
