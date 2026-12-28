"""The simplest Qrain generator: the inputs walk the pointer to an answer bit."""


def plain(table: str) -> str:
    # An answer every second cell, the last row's first.
    code = ">>".join("+" if entry == "1" else "++-" for entry in reversed(table))
    n = len(table).bit_length() - 1
    code += ">" * (2 * n - 1)
    # A byte ends in a 0 bit once its low one is gone, so a 1 leaves the loop.
    for place in reversed(range(1, n)):
        code += ",[-" + "<<" * (1 << place) + "]<<"
    # A flag two cells left of the last input says it was 0; its other bits end
    # the answer.
    return code + ",<<+>>[-<<-<.>>>]<<[->>-<.<]>>."


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "signed weights": ("signed_sums", ()),
    "word of answers": ("word_lookup", ...),
    "four rows a cell": ("_QUADS", False),
    "state walk": ("walked", None),
}
