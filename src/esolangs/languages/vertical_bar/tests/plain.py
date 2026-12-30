"""The simplest Vertical bar generator: the decision tree that balances its rows."""

from esolangs.languages.vertical_bar.generator import _tree


def plain(table: str) -> str:
    return str(_tree(table).source)


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "banded pages": ("_banded", None),
    "row pages": ("_rowpages", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("grid_walk", None),
}
