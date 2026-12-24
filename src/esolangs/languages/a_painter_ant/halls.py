"""A Painter Ant lookups in turn: each corridor's answer picks the next's half.

Stage ``k`` is a white corridor on row ``6k``, its lane a row north and its
answers a row south (:func:`~esolangs.generation.projection.split_chains`).
A walk ends on the corridor for a one and on the answer row for a zero;
``SN`` turns that into the corridor or the white rail a row below the
answers, and walking west along either stops at the corridor's west end or at
the rail's, which are the bit's weight apart.  A column goes down from each
to two rows above the next corridor, and the next walk starts two columns
east of it, so each corridor ends further west than the one before.  The
last's shaft, the westmost column, is white all the way up: the way home.

A pass opens with capitals alone, which on the first pass's black grid move
nothing; later they walk from the answer to the first corridor's row.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import accumulate

from esolangs.generation.projection import input_weights
from esolangs.generation.template import InputSlot, TemplateToken
from esolangs.languages.a_painter_ant.lanes import Brush


def halls(tables: Sequence[str], slot: InputSlot) -> list[TemplateToken] | None:
    """Return the program looking ``tables`` up in turn, or None if too narrow."""
    first, *later = (input_weights(t, len(t).bit_length() - 1) for t in tables)
    bits = [stage.weights[0] for stage in later]
    # The two steps east must clear the rail's column.
    if min(bits) < 4:
        return None
    steps = list(accumulate((2 - bit for bit in bits), initial=0))
    home = steps[-2] - bits[-1]
    starts = [step - home for step in steps]
    wests = [start - bit for start, bit in zip(starts, bits, strict=False)]
    ends = [
        start + len(stage.table) - 1
        for start, stage in zip(starts, (first, *later), strict=True)
    ]
    bottom = 6 * len(later)
    white = {(0, y) for y in range(bottom)}
    white |= {(x, bottom) for x in range(ends[-1] + 1)}
    for at, (start, west, end) in enumerate(zip(starts, wests, ends, strict=False)):
        y = 6 * at
        white |= {(x, y) for x in range(west, end + 1)}
        white |= {(x, y + 2) for x in range(start, end + 1)}
        white |= {(west, y + down) for down in range(1, 5)}
        white |= {(start, y + down) for down in (3, 4)}
    # A one stops at the west end, so the bit's one half comes first.
    turned = [
        stage.table[bit:] + stage.table[:bit]
        for stage, bit in zip(later, bits, strict=True)
    ]
    for at, answers in enumerate((first.table, *turned)):
        white |= {
            (starts[at] + i, 6 * at + 1) for i, bit in enumerate(answers) if bit == "1"
        }
    brush = Brush(white)
    brush.fill(sorted(white))
    brush.go(starts[0], 0)
    out: list[TemplateToken] = [
        "N" + "W" * ends[-1] + "N" * bottom + "".join(brush.text)
    ]
    weights = [first.weights, *(stage.weights[1:] for stage in later)]
    for at, stage in enumerate(weights):
        for weight in stage:
            out += [slot, "E" * weight + "SN"]
        if at < len(later):
            out.append("sSN" + "W" * (ends[at] - wests[at]) + "SSSSeEeEsS")
    out.append("s")
    return out
