"""The simplest Underload generator: drop entries by the row, print the next.

A set input is the string that drops the entry under the top one.  Doubled to
its place and joined, the inputs drop as many entries as the row's number.
"""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = TEMPLATE_CHAR * (4 * n)
    for place in range(n):
        # The top string is joined to those before it once they are begun.
        code += ("~" if place else "") + ":*" * place + ("*" if place else "")
    entries = "".join(f"({entry})" for entry in reversed(table))
    return code + f"({entries}())~*^!S"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "repeated entries": ("_repeated", "".join),
    "signed weights": ("signed_lookups", ()),
    "coded entries": ("_coded_list", ...),
    "marked list": ("_marked_list", ...),
    "state walk": ("walked", None),
}
