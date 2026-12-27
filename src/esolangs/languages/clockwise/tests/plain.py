"""The simplest Clockwise generator: a countdown over the whole table.

Row 0 prints the digit's first six bits.  A head reads a character, whose last
bit stays, and all but the last lead to a gadget: an index ``i`` leaves its
``!``/``-`` row at the ``i``-th ``!``, and running back west along the row
below adds two for each one passed.  Under the table's own row each entry
prints its bit and turns onto the return rail.
"""

HEAD = "R ....... "


def plain(table: str) -> str:
    inputs = len(table).bit_length() - 1
    # The wire over the gadgets, their two rows, the turn under them, the rail.
    wire, count, back, turn, rail = (
        "S;+;;+;;;S",
        " " * 9,
        " " * 9,
        " " * 9,
        "R" + " " * 8,
    )
    for level in range(1, inputs):
        more = (1 << level) - 1
        width = len(HEAD) + 3 * more + 1
        wire += "R" + " " * 7 + "R" + " " * (width - 9)
        count += HEAD + "!- " * more + "!"
        back += " " * 9 + "R" + "!++" * more + "!"
        turn += "RR".ljust(width)
        rail += " " * width
    # An entry's column: its test, its bit, the print and the turn west.
    count += HEAD + "-".join("!" * len(table))
    back += " " * 10 + " ".join(" +"[int(bit)] for bit in table)
    turn += "RR".ljust(10) + " ".join(";" * len(table))
    # Between two turns the accumulator is set to let the pointer by.
    rail += " " * 10 + "".join({"0": "!+", "1": "?S"}[bit] for bit in table)[:-1]
    rows = [wire + "R", count, back, turn, rail]
    return "\n".join(row.rstrip() for row in rows)


ROUTES = {
    "constants": ("constant_output", None),
    "four quarters": ("_four_quarters", None),
    "quads": ("_quads", None),
    "ignored inputs": ("essential_inputs", lambda _, n: [*range(n)]),
    "merged rails": ("_merged", None),
    "there and back": ("_there_and_back", None),
}
