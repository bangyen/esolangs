"""The simplest SLOW ACV MAMMALIAN generator: a jump into a table of toggles.

Array 0's sum gathers the inputs: it doubles between reads, past the seventh
input another array's sum is added on a 1, and rows land two slots apart so
either reading of LEAPFROG lands past a SPRINT that does nothing.  From the row
on, each DIGEST turns the accumulator between the sum and 0, and the ending
sends 0 to an array whose head is the character 1, anything else to one whose
head is 0.  It is the doubled route with every other route off.
"""

from esolangs.generation.projection import WeightedLookup
from esolangs.languages.slow_acv_mammalian.generator import _doubled


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    weights = tuple(1 << n - 1 - i for i in range(n))
    source = _doubled(WeightedLookup(weights, table))
    assert source is not None
    return source


ROUTES = {
    "constants": ("constant_output", None),
    "counted seeds": ("_counts_seeds", False),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "symmetric counts": ("symmetric_lookup", None),
    "ring": ("ringed", None),
    "state walk": ("machine", None),
}
