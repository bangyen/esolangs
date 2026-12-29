"""The simplest Malbolge generator: one answer cell a row pair, at one address rule."""

from esolangs.languages.malbolge.generator import digits
from esolangs.languages.malbolge.generator.isa import _render
from esolangs.languages.malbolge.generator.pointers import _table_char


def plain(table: str) -> str:
    """Write each pair's answer character into the arity's fixed program.

    The program around the cells comes from the generator: it takes the number
    of inputs, and never sees the table.
    """
    n = len(table).bit_length() - 1
    code, cells, words = digits._digits(n)
    pairs = [table[row : row + 2] for row in range(0, len(table), 2)]
    answers = {
        cell: _table_char(cell, pair) for cell, pair in zip(cells, pairs, strict=True)
    }
    return _render(code | answers, words)


ROUTES = {
    "constants": ("constant_output", None),
    # The short last groups of digits.py, each a piece of its own.
    "rotations_only": ("digits._ROTATIONS_ONLY", False),
    "one_chain": ("digits._ONE_CHAIN", False),
    "two_chains": ("digits._TWO_CHAINS", False),
    "early_short": ("digits._EARLY_SHORT", False),
    "short_finishes": ("digits._SHORT_FINISHES", ()),
}
