"""A Painter Ant Boolean generator: a scan of the answers in the source.

The scan holds the index in the ant's coordinate, one column per row, and
reads it in one ``w`` and one letter a row.  Where shorter, the folded scan
(folded.py) spreads the index over rows and columns, raced at every count of
level inputs, and spends a letter only on the rows of ones, its last pass
walking the ants into the walls; or a corridor holds a white cell an index
(:func:`_corridor`).
Scan and corridor also take the inputs' sums that decide the table, by weights of
either sign or above 0, for the row.  Constant tables restore each input to one
white origin, then leave it black or white.

Size:
    O(T) characters. n=10 parity: 98 chars. n=10 and: 86 chars.

Decisions:
    The ant counts through every row, so no subtree folds or is shared.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    input_weights,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.folded import gathered

__all__ = ["a_painter_ant"]

_INPUT = InputSlot(1, PAIR)
#: The folded scan's layout: its last pass walks the ants into the walls
#: (gathered), never longer on the tables measured, or a walk after it does (folded).
_FOLDED = gathered


def a_painter_ant(truth_table: str) -> str:
    """Build an A Painter Ant template: one run per input, its weight a walk."""
    return _program(truth_table).source


def _program(truth_table: str) -> TemplateLayout:
    """Build the shortest scan or corridor, or a constant origin with input resets."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # n enters black north; N stays put. S returns to the white origin
        # in both cases, so the next setter sees the same two neighbours.
        end = "p" if bit == "0" else ""
        return layout_fragments(("P", *((_INPUT, "S") * n), end))
    lookup = input_weights(truth_table, n)
    live = sum(map(bool, lookup.weights))
    programs = [_folded_scan(lookup, k) for k in range(2, live)]
    for index in _indexes(lookup):
        programs += [_scan(index.outputs, index.weights), _corridor(index, n)]
    return layout_fragments(min((p for p in programs if p is not None), key=_size))


def _folded_scan(lookup: WeightedLookup, k: int) -> list[TemplateToken] | None:
    """Lay the folded scan out with ``k`` level inputs, in the shipped layout."""
    return _FOLDED(*lookup, _INPUT, k)


def _size(parts: Sequence[TemplateToken]) -> int:
    return sum(map(len, parts))


def _indexes(lookup: WeightedLookup) -> Iterator[SignedSum]:
    """Yield the row number and each sum of the inputs that decides the table."""
    yield SignedSum(lookup.weights, 0, lookup.table)
    for found in (_signed(lookup), _positive(lookup)):
        if found is not None:
            yield found


def _signed(lookup: WeightedLookup) -> SignedSum | None:
    return _summed(lookup, negative=True)


def _positive(lookup: WeightedLookup) -> SignedSum | None:
    return _summed(lookup, negative=False)


def _summed(lookup: WeightedLookup, *, negative: bool) -> SignedSum | None:
    """Weigh the live inputs, an ignored one 0, or None without fewer sums than rows."""
    live = [at for at, weight in enumerate(lookup.weights) if weight]
    if (found := signed_sum(lookup.table, len(live), negative=negative)) is None:
        return None
    weights = [0] * len(lookup.weights)
    for at, weight in zip(live, found.weights, strict=True):
        weights[at] = weight
    return SignedSum(tuple(weights), found.low, found.outputs)


def _scan(table: str, weights: Sequence[int]) -> list[TemplateToken]:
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


def _corridor(index: SignedSum, n: int) -> list[TemplateToken] | None:
    """Walk a white corridor over the answers, or None with a weight below 0.

    Row -1 is the never-painted lane, row 0 the corridor and row 1 the answers.
    Each input is ``n`` (into the lane) or ``N`` (blocked), then ``E`` by its
    weight, which only the corridor allows, then ``SN``; a pass ends on the
    answer, or for a one on the corridor above it.  The corridor is built
    westward from its far end, so the build ends at the origin.

    None too past ``2T/n`` painted cells from six inputs: the scans leave
    O(sqrt T) bits, and a corridor's cells take more.
    """
    weights, _, answers = index
    if min(weights) < 0:
        return None
    paints = len(answers) + answers.count("1")
    if n >= 6 and paints > 2 * (1 << n) // n:
        return None
    # ``sPN`` paints an answer on pass 1 and is harmless later.
    cells = "wPW".join("sPN" * (bit == "1") for bit in reversed(answers))
    out: list[TemplateToken] = ["N" + "E" * (len(answers) - 1) + "P" + cells]
    for weight in weights:
        out += [_INPUT, "E" * weight + "SN"]
    # ``s`` steps onto a black answer; a white one leaves the ant on white.
    return [*out, "s"]


def a_painter_ant_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _program(request.table)
