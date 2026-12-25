"""The simplest ROTfuck generator: the pointer walks a strip of the table.

Entries stand on every other cell, the first highest.  Each input is read on
the cell between them that the ones before it lead to, and a 1 moves on by
twice its place value.
"""

from esolangs.languages.rotfuck.generator import _Builder, _parse


def plain(table: str) -> str:
    code = ">>".join("+" * int(entry) for entry in reversed(table)) + ">"
    # A 0 before the first 1 needs no step.
    code = code.lstrip(">")
    place = len(table) // 2
    while place:
        code += "," + "-" * 48 + "[-" + "<<" * place + "]"
        place //= 2
    # The builder spells each command as many steps on as were run before it.
    out = _Builder()
    out.emit(_parse(code + "++++++[<++++++++>-]<."))
    return out.text()


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "digits": ("_digits", "+" * 30000),
    "paired rows": ("_paired", "+" * 30000),
    "signed weights": ("signed_sums", ()),
    "held walk": ("held_walks", ()),
}
