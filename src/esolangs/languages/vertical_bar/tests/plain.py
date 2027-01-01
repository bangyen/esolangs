"""The simplest Vertical bar generator: two rows, read at the row number."""

from esolangs.generation.grid import grid_rank
from esolangs.languages.vertical_bar.fill import filled
from esolangs.languages.vertical_bar.generator import _drawn


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    weights = [1 << i for i in reversed(range(n))]
    drawn = []
    for clear in (True, False):
        layout = filled(_drawn(weights, table, clear=clear))
        assert layout is not None
        drawn.append(layout.source)
    return min(drawn, key=grid_rank)


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "signed weights": ("signed_sum", None),
}
