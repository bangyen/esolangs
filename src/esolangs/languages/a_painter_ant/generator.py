"""A Painter Ant Boolean generator: weighted corridor or source scan.

For indexed tables, row -1 is the never-painted lane, row 0 the white
corridor, row +1 the answers. Each input is ``n`` (into the lane) or ``N``
(blocked), then
``E`` x ``2**(n-1-i)`` which only the corridor allows, then ``SN``; a pass
ends on the answer, or for a one on the white corridor above it.  The
corridor ends where the trailing run of equal answers starts: a walk halts
there, and every index past it shares its answer.  Constant roots restore
each input to one white origin, then leave it black or white.

The mirror (:func:`_flipped`) trims the leading run instead: the corridor
holds the top index first, a zero input
walks the black lane east, and a white wall cell with its lane stopper
clamps the walk.  Either corridor may paint its answers on the zeros
instead of the ones, which reads complemented; a start ``S`` for ``N`` and a
tail ``nN`` (a zero rests on the lane, a one a cell up) undo it.

The east corridor is built westward from its far end, so the ant ends the
build at the origin and the program needs one ``E`` run (to the far end, for
later passes) instead of two ``W`` runs.
All-but-one thresholds build the mirror westward from its wall too
([ablations.eastward_flipped_build]).

The source scan holds the index in the ant's coordinate, one column per
row, and reads it in one ``w`` and one letter a row.  From five inputs
it races the corridors (from six, those with at most 2T/n paint commands).
From six it also races the folded scan (folded.py), which spreads the index
over rows and columns and spends a letter only on one answer's rows.  That
ships balanced tables from seven, and no corridor over about 6 sqrt T cells
beats it.  Interchangeable inputs share a weight in a second set of
corridors, so a symmetric table walks its answers by count.  Where the leading
inputs leave only two tables, one corridor finds which and a second takes that
bit for its first input (:func:`_split`).  A table a small state machine
answers is walked with the state as the ant's row
(:func:`~esolangs.languages.a_painter_ant.lanes.lanes`).

Size:
    O(T) characters. n=10 parity: 98 chars. n=10 and: 58 chars.  The lane
    walk is O(n S^2) for S states: two adjacent ones at n=12, 2,895 chars
    against 5,707.

Decisions:
    Interior runs stay: the ant counts through every row, so no subtree
    folds or is shared.
"""

from collections.abc import Iterator, Sequence
from itertools import chain

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, near_unanimity
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.folded import folded
from esolangs.languages.a_painter_ant.lanes import lanes

__all__ = ["a_painter_ant"]

_INPUT = InputSlot(1, PAIR)


def a_painter_ant(truth_table: str) -> str:
    """Build an A Painter Ant template: one run per input, weight in the ``E`` walk."""
    return _program(truth_table).source


#: The most states walked: drawing is quadratic in them, and no more has won.
_STATES = 15


def _program(truth_table: str) -> TemplateLayout:
    """Build the indexed corridor or a constant origin with input resets."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # n enters black north; N stays put. S returns to the white origin
        # in both cases, so the next setter sees the same two neighbours.
        end = "p" if bit == "0" else ""
        return layout_fragments(("P", *((_INPUT, "S") * n), end))
    # An ignored input walks no ``E``: the corridor is the essential inputs'.
    weights, table = input_weights(truth_table, n)
    candidates = _corridors(table, weights, westward=near_unanimity(truth_table, n))
    if n == 5:
        candidates = chain(candidates, (_coordinate(table, weights),))
    if n >= 6:
        paint_limit = 2 * len(truth_table) // n
        candidates = (
            parts
            for parts in candidates
            if sum(part.count("P") for part in parts if isinstance(part, str))
            <= paint_limit
        )
        candidates = chain(candidates, (_coordinate(table, weights),))
        if sum(map(bool, weights)) >= 3:
            scans = (folded(table, weights, _INPUT, marked=bit) for bit in "01")
            candidates = chain(candidates, scans)
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 6,917 -> 82 chars.
    for shared, low, answers in signed_sums(WeightedLookup(weights, table)):
        if not low:
            candidates = chain(candidates, _corridors(answers, shared, westward=False))
        candidates = chain(candidates, (_coordinate(answers, shared),))
    candidates = chain(candidates, _split(truth_table, n))
    if (found := machine(truth_table, _STATES)) is not None:
        candidates = chain(candidates, (lanes(found, n, _INPUT),))
    parts = min(candidates, key=_size)
    return layout_fragments(parts)


def _split(truth_table: str, n: int) -> Iterator[list[TemplateToken]]:
    """Yield the programs that look two halves up in turn.

    Two corridors, rows 0 and 6, lanes a row north and answers a row south
    (:func:`~esolangs.generation.projection.split_tables`).  The first ends on
    row 0 for a one and row 1 for a zero; ``SN`` turns that into row 0 or the
    white rail on row 2, and walking west along either stops at column 0 or at
    ``far``, the bit's weight.  Both go down to the second corridor.  Columns
    0 and ``far`` are white to row 4, column 0 on to row 6, the way home.

    A pass opens with capitals alone, which on the first pass's black grid
    move nothing; later they walk from the answer to (0,0).  Painting is by
    paired moves, so every pass paints the same cells.
    """
    for m, bit, rest in split_tables(truth_table, n):
        first, second = input_weights(bit, m), input_weights(rest, n - m + 1)
        state, *later = second.weights
        far = len(second.table) // 2
        # The shift right at row 4 must clear the rail's column.
        if state and far >= 4:
            yield _split_corridors(first, later, second.table, far)


def _split_corridors(
    first: WeightedLookup, later: Sequence[int], table: str, far: int
) -> list[TemplateToken]:
    """Return one split's program; ``table`` is indexed by the bit, then ``later``.

    A pair ``eE`` steps once unless the next cell is black and the one past it
    white, ``Ee`` unless it is the other way round; each walk picks by that.
    """
    size = len(first.table)
    end = far + size - 1
    # A one stops at column 0, so the bit's one half comes first.
    answers = table[far:] + table[:far]
    last = 2 + len(answers) - 1
    home = "N" + "W" * max(last, end) + "N" * 6
    # Column 0 down, row 6 east, its answers on the way back, and up.
    build = "P" + "sSP" * 6 + "eEP" * last
    build += "wW".join("sSPnN" if one == "1" else "" for one in reversed(answers)) + (
        "wWwW" + "nN" * 6
    )
    # Row 0 east, its answers on the way back, column 0 down to row 2.
    build += "eEP" * end
    build += "wW".join("sSPnN" if one == "1" else "" for one in reversed(first.table))
    build += "wW" * far + "sSsS"
    # The rail east, column ``far`` to row 4 from its first cell, and home.
    build += "Ee" * far + "P" + "sSP" * 2 + "nN" * 2
    build += "EeP" * (size - 2) + "eEP"
    build += "wW" * (size - 1) + "Ww" * (far - 1) + "wW" + "nN" * 2
    out: list[TemplateToken] = [home + build + "eE" * far]
    for weight in first.weights:
        out += [_INPUT, "E" * weight + "SN"]
    out.append("sSN" + "W" * end + "SSSSeEeEsS")
    for weight in later:
        out += [_INPUT, "E" * weight + "SN"]
    out.append("s")
    return out


def _size(parts: list[TemplateToken]) -> int:
    return sum(map(len, parts))


def _corridors(
    table: str, weights: Sequence[int], *, westward: bool
) -> Iterator[list[TemplateToken]]:
    """Yield the east and mirror corridors in source-size tie order."""
    mirror = _westward_flipped if westward else _flipped
    for build in (_east, mirror):
        for invert in (False, True):
            yield build(table, weights, invert=invert)


def _coordinate(table: str, weights: Sequence[int]) -> list[TemplateToken]:
    """Keep the row index in the ant's position and the answers in source.

    One column per index: the scan parks at (-1,0) between whites at
    (-2,0), (-1,-1) and (-1,1), and every cell beside row 0 east of it is
    black, so only the letter read on arrival can move the ant off.
    """
    # The three pass starts -- the initial (0,0), the black answer (-1,0)
    # and the white answer (-1,1) -- all reach (-1,0) by ``wsn``.  Each
    # paired move (``nN`` ...) steps once whatever the colour, so the
    # parking cells repaint identically every pass.  Enter the lane at (1,3).
    # A second negative weight blackens a mark, so on the next pass ``eE`` would
    # step twice: with one, both marks are reached from the lane.
    behind = 0
    signed = min(weights) < 0
    out: list[TemplateToken] = ["wsn" + "nNPwWPsSPsSPsSPeEPnNPn" + "eessSs"]
    for weight in weights:
        if weight < 0:
            # Mark (x+1,2) alone: a zero climbs, is blocked, and ``E`` steps it
            # onto the mark; a one walks the lane, one column further.
            out.extend(("enNPswnNps", _INPUT, "e" * (1 - weight) + "Esn"))
            behind += 1
            continue
        # Mark (x,2) and (x+1,2): a one climbs onto the mark and is blocked;
        # a zero walks the lane and returns through row 4.
        marks = "enNPswnNPs" if signed else "nNPeEPWs"
        out.extend((marks, _INPUT, "e" * weight + "sn"))
    # Climb to row 0 and step once more, so the last index parks on the
    # last letter.  Reverse row order because zero inputs advanced the index.
    scan = "".join("w" + ("S" if bit == "1" else "N") for bit in reversed(table))
    # A white answer may rest on (-1,2): N lifts it to (-1,1); s drops a
    # black answer from (-1,-1) to (-1,0).
    out.append("nNnnw" + "wN" * behind + scan + "Ns")
    return out


def _answers(out: list[TemplateToken], bit: str, *, invert: bool) -> None:
    """Paint the answer cell under the ant on pass 1; harmless later."""
    if (bit == "1") != invert:
        out.append("sPN")


def _east(table: str, weights: Sequence[int], *, invert: bool) -> list[TemplateToken]:
    """Corridor from index 0 east to the trailing run's first answer."""
    size = len(table.rstrip(table[-1])) + 1
    # Later passes start on the answer: ``E`` runs to the east end, and the
    # build walks west back to the origin, so no return walk is needed.
    cells = table[:size][::-1]
    out: list[TemplateToken] = ["SN"[not invert], "E" * (size - 1), "P"]
    _answers(out, cells[0], invert=invert)
    for bit in cells[1:]:
        out.append("wPW")
        _answers(out, bit, invert=invert)
    for weight in weights:
        out.append(_INPUT)
        out.append("E" * weight + "SN")
    # ``s`` steps onto a black answer; a white one leaves the ant on white.
    out.append("s" + "nN" * invert)
    return out


def _flipped(
    table: str, weights: Sequence[int], *, invert: bool
) -> list[TemplateToken]:
    """Corridor from the top index, a zero input walking the lane east.

    Complemented inputs make AND-like tables (a long leading run) as cheap as
    OR-like ones.  The lane stays black, so ``e`` walks it; a white wall cell
    past the last answer and its lane stopper clamp that walk, and the wall
    refuses ``e`` for a one input, which stays in the corridor.
    """
    run = len(table) - len(table.lstrip(table[0]))
    cells = table[run - 1 :][::-1]
    out: list[TemplateToken] = ["SN"[not invert], "W" * (len(cells) - 1), "P"]
    _answers(out, cells[0], invert=invert)
    for bit in cells[1:]:
        out.append("ePE")
        _answers(out, bit, invert=invert)
    # Wall cell, then its lane stopper; ``S`` returns on pass 1 only.
    out.append("ePEnPS" + "W" * len(cells))
    for weight in weights:
        out.append(_INPUT)
        out.append("e" * weight + "SN")
    out.append("s" + "nN" * invert)
    return out


def _westward_flipped(
    table: str, weights: Sequence[int], *, invert: bool
) -> list[TemplateToken]:
    """Build from the wall westward, ending at the selector's origin."""
    run = len(table) - len(table.lstrip(table[0]))
    cells = table[run - 1 :]
    # Each later pass reaches the wall, then takes exactly len(cells) west
    # steps. PnPS plants the wall and lane stopper only on the first pass.
    out: list[TemplateToken] = ["SN"[not invert], "E" * len(cells), "PnPS"]
    for bit in cells:
        out.append("wPW")
        _answers(out, bit, invert=invert)
    for weight in weights:
        out.append(_INPUT)
        out.append("e" * weight + "SN")
    out.append("s" + "nN" * invert)
    return out


def a_painter_ant_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _program(request.table)
