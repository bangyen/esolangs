"""The simplest Vines generator: the bank and phase readers at every input.

Every input is kept, so the seeds take the slots of the program of all ``n``
inputs, in input order left to right, and each goes to the bit its seed folds.
"""

from esolangs.generation.projection import read_at
from esolangs.languages.vines.generator import _drawn, _program


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    shape = _program("0" * len(table)).ground
    slots = [seed[1] for _, seed in sorted(shape.items()) if isinstance(seed, tuple)]
    order = [0] * n
    for i, slot in enumerate(slots):
        order[slot] = i
    garden = _program(read_at(table, order, n))
    for col, seed in garden.ground.items():
        if isinstance(seed, tuple):
            garden.ground[col] = ("in", order[seed[1]])
    return _drawn(garden).source


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "ignored inputs": ("essential_inputs", _every_input),
}
