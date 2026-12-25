"""The simplest Vertical bar generator: the decision tree that balances its rows."""

from esolangs.languages.vertical_bar.generator import _tree


def plain(table: str) -> str:
    return str(_tree(table).source)


ROUTES = {
    "a cell a row": ("_rows", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("grid_walk", None),
}
