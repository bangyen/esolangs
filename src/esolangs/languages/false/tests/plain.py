"""The simplest FALSE generator: the answers on the stack, picked by the row."""


def plain(table: str) -> str:
    """Push the answers, the first on top, a repeated one by ``$``."""
    n = len(table).bit_length() - 1
    pushes = ""
    last = ""
    for answer in reversed(table):
        # A digit after ``$`` needs no space, one after a digit does.
        spaced = f" {answer}" if pushes[-1:].isdigit() else answer
        pushes += "$" if answer == last else spaced
        last = answer
    return pushes + "^" + "$+^+" * (n - 1) + f"{48 * (len(table) - 1)}-O."


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "shared subtrees": ("_alike", lambda *_: False),
    "state walk": ("machine", None),
    "signed weights": ("signed_sums", ()),
    "chunk lookup": ("_chunked", None),
    "picked chunks": ("_PICKED", (0,)),
    "folded decode": ("_FOLDED", False),
}
