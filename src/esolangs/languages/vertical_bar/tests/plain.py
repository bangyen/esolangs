"""The simplest Vertical bar generator: the decision tree that balances its rows."""

from esolangs.languages.vertical_bar.generator import _tree


def plain(table: str) -> str:
    return str(_tree(table).source)


ROUTES = {
    "paged rows": ("_paged", None),
    "whole rows": ("_whole", lambda table, _: _tree(table)),
    "signed weights": ("signed_sum", None),
    "state walk": ("grid_walk", None),
}
