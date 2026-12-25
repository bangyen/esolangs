"""The simplest Very logical esolang generator: a full ``?`` tree over the inputs.

``? one zero`` reads a bit and goes on as one of its halves, handing it the
argument ``I``; a leaf is the ``1`` or ``0`` that prints with it.
"""


def plain(table: str) -> str:
    def tree(half: str) -> str:
        middle = len(half) // 2
        if not middle:
            return half
        return f"``?{tree(half[middle:])}{tree(half[:middle])}"

    return f"`{tree(table)}i"


ROUTES = {
    "ignored inputs": (
        "_node",
        lambda ab, one, zero: ab.join(ab.join("?", one), zero),
    ),
    "shared subtrees": ("_limits", ()),
    "lookup": ("lookup", ...),
    "state walk": ("walk", None),
}
