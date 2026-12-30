"""The simplest Backstroke generator: every input drops its share of the answers."""

from esolangs._bindings import TEMPLATE_CHAR


def plain(table: str) -> str:
    """An input runs the router after it on a 0 and skips it on a 1.

    The router moves the first ``half`` answers behind itself and leaves the
    later inputs in place, so the answers stand in reverse row order.  The
    first answer left after the last input is the row's: ``[(0) 1]`` is 0,
    ``[0 (1)]`` 1.  A last ``[1 (0)]`` takes the pointer past the end.
    """
    n = len(table).bit_length() - 1
    units = []
    for i in range(n):
        deeper = 2 * (n - 1 - i)
        half = 1 << (n - 1 - i)
        moved = [*range(1 + deeper, 1 + deeper + half), 0, *range(1, 1 + deeper)]
        drop = " ".join(str(at) if at else "(0)" for at in moved)
        units += [f"[{TEMPLATE_CHAR * 5}]", f"[{drop}]"]
    units += ["[0 (1)]" if bit == "1" else "[(0) 1]" for bit in reversed(table)]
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
