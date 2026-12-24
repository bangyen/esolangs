"""The simplest 6-5 generator: the pointer walks a strip of the table.

Entries stand on every other cell.  Each input is read on the cell between them
that the ones before it lead to; a 0 jumps over its moves.
"""


def plain(table: str) -> str:
    size = len(table)
    # 48 is eight sixes, 49 four of them and five fives.
    strip = "".join("13" + ("66665555531" if x == "1" else "6666666631") for x in table)
    code, place, label = strip + "33" * size, size // 2, 1
    while place:
        # Three sixes less, "1" is 31, the digit V.
        code += f"B9997V8{label:X}" + "1" * place + "4"
        place //= 2
        label += 1
    return code + "13A"


ROUTES = {
    "signed weights": ("signed_sums", ()),
    "split": ("_six_five_split", ()),
    "state walk": ("walked", None),
    "paired walk": ("paired", ()),
}
