"""The simplest Vertical bar generator: two rows, read at the row number."""

from esolangs.generation.grid import grid_rank
from esolangs.languages.vertical_bar.generator import _drawn


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    weights = [1 << i for i in reversed(range(n))]
    drawn = [_drawn(weights, table, clear=clear).source for clear in (True, False)]
    return min(map(str, drawn), key=grid_rank)


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "banded pages": ("_banded", None),
    "row pages": ("_rowpages", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("grid_walk", None),
}
