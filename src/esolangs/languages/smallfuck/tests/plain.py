"""The simplest Smallfuck generator: tally the row past the inputs, walk it back.

The inputs are the tape's first cells; input i weighs 2^i.  A set input clears
itself, appends its weight's ones to a run from cell n + 1 and comes back over
them to cell n.  Cell 0 is then set, ``[*>]`` clears the run and stops at cell
n + 1 plus the row, and each entry steps left once, a 0 clearing the cell it
reaches, which only the row's own, on cell 0, holds set.  Going on past the left
end halts there.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    rows = [int(f"{row:0{n}b}"[::-1], 2) for row in range(1 << n)]
    steps, at = "", 0
    for i in range(n):
        ones = "*>" * ((1 << i) - 1) + "*"
        steps += _go(at, i) + f"[*{'>' * (n + 1 - i)}[>]{ones}[<]{'<' * (n - i)}]"
        at = i
    steps += _go(at, 0) + "*" + ">" * (n + 1) + "[*>]"
    marks = "".join(
        "<" + "[*]" * (answer == "0")
        for answer in "1" * n + "".join(map(table.__getitem__, rows))
    )
    return steps + marks


def _go(at: int, to: int) -> str:
    return ">" * (to - at) if to >= at else "<" * (at - to)


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "signed weights": ("signed_sums", ()),
    "branches": ("_branching", None),
    "state walk": ("walk", None),
    "painted walks": ("_WALKS", ("mark",)),
    "tally beside the input": ("_COUNT", False),
}
