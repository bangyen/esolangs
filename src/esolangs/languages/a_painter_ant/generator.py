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

The source scan holds the index in the ant's coordinate. From six inputs
it races corridors with at most 2T/n paint commands, keeping workspace
linear in T. Generated templates can reverse setters to move a
contrasting prefix block next to the start of the corridor.

Size:
    O(T) characters. n=10 parity: 5,270 chars. n=10 and: 1,063 chars.

Decisions:
    Interior runs stay: the ant counts through every row, so no subtree
    folds or is shared.
"""

from collections.abc import Iterator, Sequence
from itertools import chain

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, near_unanimity
from esolangs.generation.projection import background_prefixes, input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.a_painter_ant.descriptor import PAIR

__all__ = ["a_painter_ant"]

_INPUT = InputSlot(1, PAIR)
_FLIPPED_INPUT = InputSlot(1, (PAIR[1], PAIR[0]))


def a_painter_ant(truth_table: str) -> str:
    """Build an A Painter Ant template: one run per input, weight in the ``E`` walk."""
    return _program(truth_table).source


def _program(truth_table: str, *, reindex: bool = False) -> TemplateLayout:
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
    if n >= 6:
        paint_limit = 2 * len(truth_table) // n
        candidates = (
            parts
            for parts in candidates
            if sum(part.count("P") for part in parts if isinstance(part, str))
            <= paint_limit
        )
        candidates = chain(candidates, (_coordinate(table, weights),))
        if reindex:
            candidates = chain(
                candidates, _prefix_corridors(table, weights, paint_limit)
            )
    parts = min(candidates, key=_size)
    return layout_fragments(parts)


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


def _prefix_corridors(
    table: str, weights: Sequence[int], paint_limit: int
) -> Iterator[list[TemplateToken]]:
    """Move a contrasting prefix block to index zero by reversing setters."""
    for mask, last in background_prefixes(table):
        if last + 2 > paint_limit:
            continue
        shifted = "".join(table[row ^ mask] for row in range(len(table)))
        for invert in (False, True):
            parts = _east(shifted, weights, invert=invert)
            if (
                sum(part.count("P") for part in parts if isinstance(part, str))
                <= paint_limit
            ):
                setters = iter(
                    _FLIPPED_INPUT if mask & weight else _INPUT for weight in weights
                )
                yield [next(setters) if part is _INPUT else part for part in parts]


def _coordinate(table: str, weights: Sequence[int]) -> list[TemplateToken]:
    """Keep the row index in the ant's position and the answers in source."""
    # In lane coordinates, reset to (-2,-2) from the initial (-1,-2),
    # the black answer (0,-2), or the white answer (-2,-3).
    reset = "SWEpwwWPe"
    north = "nNPeEPWwWPEs"
    south = "sSPsSPwWPENwWPEn"
    enter = "eepss"
    out: list[TemplateToken] = [reset + north + south + enter]
    for weight in weights:
        # Mark the east and south neighbours. A zero walks over the lane;
        # a one is blocked in both directions. The even base stays black.
        out.extend(("eEPwsSPn", _INPUT, "e" * (2 * weight) + "s"))
    # Reverse row order because zero inputs advanced the index.
    out.append(
        "nn" + "".join("ww" + ("S" if bit == "1" else "N") for bit in reversed(table))
    )
    out.append("NEsnPNes")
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
    return _program(request.table, reindex=True)
