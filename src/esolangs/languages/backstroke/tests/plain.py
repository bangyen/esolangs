"""The simplest Backstroke generator: every input drops its share of the answers."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    """An input is the identity or a swap of the two instructions after it.

    The one that runs keeps everything, or moves the first ``half`` answers
    behind itself and leaves the later inputs in place.  The first answer left
    after the last input is the row's: ``[(0) 1]`` is 0, ``[(0) 1 2]`` 1.
    """
    n = len(table).bit_length() - 1
    units = []
    for i in range(n):
        kept = 2 + 3 * (n - 1 - i)
        half = 1 << (n - 1 - i)
        moved = [1, *range(kept, kept + half), 0, *range(2, kept)]
        drop = " ".join(str(at) if at else "(0)" for at in moved)
        units += [f"[(0) {TEMPLATE_CHAR * 3}]", "[1 (0)]", f"[{drop}]"]
    units += ["[(0) 1 2]" if bit == "1" else "[(0) 1]" for bit in table]
    return " ".join(units)


ROUTES = {
    "ignored inputs": (
        "input_weights",
        lambda table, n: ([1 << place for place in reversed(range(n))], table),
    ),
    "weighted sums": ("signed_sum", None),
    "shared subtrees": ("_shared", ["~" * 10**6]),
    "blocks": ("_blocks", ["~" * 10**6]),
}
