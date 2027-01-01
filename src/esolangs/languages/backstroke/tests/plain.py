"""The simplest Backstroke generator: every input drops its share of the answers."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    """An input runs the router after it on a 0 and skips it on a 1.

    The router moves the first ``half`` answers and their carriers behind
    itself and leaves the later inputs in place, so the answers stand in
    reverse row order.  The first answer left after the last input is the
    row's: ``[(0) 1]`` is 0, ``[0 (1)]`` 1.  Each carrier ``[2 (1) 0]`` the
    pointer reaches moves it past the next, so it ends last, and a last
    ``[1 (0)]`` takes the pointer past the end.
    """
    n = len(table).bit_length() - 1
    units = []
    for i in range(n):
        deeper = 2 * (n - 1 - i)
        half = 2 << (n - 1 - i)
        moved = [*range(1 + deeper, 1 + deeper + half), 0, *range(1, 1 + deeper)]
        drop = " ".join(str(at) if at else "(0)" for at in moved)
        units += [f"[{TEMPLATE_CHAR * 5}]", f"[{drop}]"]
    answers = ["[0 (1)]" if bit == "1" else "[(0) 1]" for bit in reversed(table)]
    units.append(" [2 (1) 0] ".join(answers))
    units.append("[1 (0)]")
    return " ".join(units)


ROUTES = {
    "ignored inputs": (
        "input_weights",
        lambda table, n: ([1 << place for place in reversed(range(n))], table),
    ),
    "weighted sums": ("signed_sum", None),
    "shared subtrees": ("_shared", ["~" * 10**6]),
    "blocks": ("_blocks", ["~" * 10**6]),
    "shared blocks": ("_paired_blocks", None),
}
#: The sharing route is the shared diagram: the rest switched off, its programs
#: for repeated tables are read alone (tests/generators/
#: test_boolean_sharing_catalogue.py).  Blocks, which every essential table
#: of one arity lays at one length, would hide it.
SHARING_ROUTE = ("weighted sums", "blocks", "shared blocks")
