r"""The simplest B-tapemark generator: the lockstep lookup at one split and fold.

Every input takes a slot, the lighter half columns; the program grid's ops fold
in rows as wide as the table, their teeth four cells deep at most.
"""

from esolangs.generation.projection import input_weights
from esolangs.languages.b_tapemark import lockstep

DEPTH = 4


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    lookup = input_weights(table, n, essential=list(range(n)))
    ops, cells = lockstep._plan(lookup, (n + 1) // 2)
    wide = max(x for x, _ in cells) + 1
    return lockstep._folded(ops, cells, max(wide, lockstep._NARROWEST), DEPTH)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "counts of 1s": ("symmetric_lookup", None),
    "splits": ("lockstep._splits", lambda used, _width: {(used + 1) // 2}),
    "fold widths": ("lockstep._folds", lambda wide, _width: {wide}),
    "fold depths": ("lockstep._DEPTHS", (DEPTH,)),
}
