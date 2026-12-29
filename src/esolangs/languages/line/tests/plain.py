"""The simplest Line generator: a drawn decision tree that tests every input.

The tree is placed by the generator's own rule (:mod:`..generator.tree`), which
no other drawing of it races.
"""

from esolangs.generation.projection import InputProjection
from esolangs.languages.line.generator.tree import tree_graph, tree_plan
from esolangs.raster import Raster


def _every_input(table: str) -> InputProjection:
    n = len(table).bit_length() - 1
    return InputProjection(n, tuple(range(n)), table)


def plain(table: str) -> Raster:
    rows = tree_plan(tree_graph(_every_input(table)), 20)().pixels
    return Raster(tuple(tuple((grey,) * 3 for grey in row) for row in rows))


ROUTES = {
    "ignored inputs": ("project_inputs", lambda table: _every_input(table.bits)),
    "lookup": ("tape_lookups", ()),
    "two rows a cell": ("paired", None),
    "doubled address": ("tape._doubled", lambda _weights: None),
    "gap table": ("gaps", lambda _lookup: None),
    "signed sums": ("signed_lookups", ()),
    "state walk": ("state_walk", None),
}
