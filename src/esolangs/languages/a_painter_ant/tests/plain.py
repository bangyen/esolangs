"""The simplest A Painter Ant generator: the row is the ant's column, one apart.

Every pass takes the ant from either resting cell to the lane, marks two cells
there for each input to climb onto or miss, and then walks west past a letter a
row; only the one read on arrival at the parking cell moves the ant off it.
"""

from esolangs.generation.projection import WeightedLookup
from esolangs.generation.template import InputSlot, TemplateToken, layout_fragments
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.folded import folded


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    out: list[TemplateToken] = ["wsnnNPwWPsSPsSPsSPeEPnNPneessSs"]
    for k in reversed(range(n)):
        out += ["nNPeEPWs", InputSlot(1, PAIR), "e" * (1 << k) + "sn"]
    letters = "".join("wS" if bit == "1" else "wN" for bit in reversed(table))
    return layout_fragments([*out, f"nNnnw{letters}Ns"]).source


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << k for k in range(n))[::-1], table),
    ),
    "folded scan": ("_folded_scan", None),
    "last pass gathers": ("_FOLDED", folded),
    "corridor": ("_corridor", None),
    "signed sums": ("_signed", None),
    "positive sums": ("_positive", None),
}
