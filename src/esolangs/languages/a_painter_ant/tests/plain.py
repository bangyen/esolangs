"""The simplest A Painter Ant generator: the row is the ant's column, one apart.

Every pass paints three white cells beside Q, walks the lane to the first
input, and runs a gadget an input that leaves no paint and moves a one west by
its weight; then it walks west past a letter a row of a one, which lifts the
ant onto A, to the walls, and ``eNPw`` takes both resting cells to Q; a tour
erases the three white cells and steps back onto Q.
"""

from esolangs.generation.projection import WeightedLookup
from esolangs.generation.template import InputSlot, TemplateToken, layout_fragments
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.generator import _finished, _frame


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    start = (1 << n) + 1
    out: list[TemplateToken] = ["pwWPsSPeneEPs" + "e" * (start - 1)]
    for k in reversed(range(n)):
        out += ["P", InputSlot(1, PAIR), "pSe" + "w" * ((1 << k) + 1) + "Wp"]
    letters = "".join(
        "w" + "N" * (table[start - x - 1] == "1") for x in range(1, start)
    )
    parts = [*out, letters + "weNPw"]
    # The dump is the box blank but for Q: the generator's own tour erases the
    # scan's three white cells; the scan's box is its own frame.
    finished = _finished(parts, _frame(parts))
    assert finished is not None
    return layout_fragments(finished).source


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n, **_: WeightedLookup(
            tuple(1 << k for k in range(n))[::-1], table
        ),
    ),
    "folded scan": ("_folded_scan", None),
    "signed sums": ("_signed", None),
}
