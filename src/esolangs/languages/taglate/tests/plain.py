"""The simplest Taglate generator: the answers in the queue, halved by each input.

The seed is a ``0`` an input, the answers from the last row to the first, and
zeros past them, each the printable character of code 0 mod 65536.  Every
input is read behind a ``0`` and taken from it, which leaves its bit; then,
from the last input on, a bit ahead of the answers drops every second one.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    seed = "0" * n + table[::-1] + "\U00020000" * (n + 2)
    lap = "gyegz" + "e" * (n + 2)
    commands = "he" * n + lap + "b" * n + lap
    for left in reversed(range(n)):
        # A 1 drops itself and the odd ones; a 0 is dropped, and the even ones.
        commands += "e" * left + "gyfegz" + "fgy" + "gyfegz" + "fegz"
        commands += "e" * (left + 1) if left else "fi"
    return seed + "\n" + commands


ROUTES = {
    # A constant ignores every input.
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "packed leaves": ("_LEAF_INPUTS", 0),
    "weighted counts": ("signed_sums", ()),
    "state walk": ("walked_taglate", None),
    "selected count": ("_selected", None),
}
