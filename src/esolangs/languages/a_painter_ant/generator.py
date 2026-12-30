"""A Painter Ant Boolean generator: a scan of the answers in the source.

The scan holds the index in the ant's coordinate, one column per row, and
reads it in one ``w`` a row and a letter a row of a one.  Where shorter, the
folded scan (folded.py) spreads the index over rows and columns, raced at every
count of level inputs, and spends a letter only on the rows of ones, its last
pass walking the ants into the walls; or a corridor holds a white cell an index
(:func:`_corridor`).
Scan and corridor also take the inputs' sums that decide the table, by weights of
either sign or above 0, for the row.  Constant tables restore each input to one
white origin, then leave it black or white.

Every route ends a pass on one cell Q, white for a one, with the same grid and
box on every row: each input's gadget erases what it paints, the ant walks the
box every row reaches, and a gather takes both answers' resting cells to Q.
The next pass starts there and erases it.

Size:
    O(T) characters. n=10 parity: 118 chars. n=10 and: 106 chars.

Decisions:
    The ant counts through every row, so no subtree folds or is shared.
    The page's ``p`` erases, so a pass can paint and clear; the final grid
    holds only what every row paints, and Q.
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


def a_painter_ant(truth_table: str) -> str:
    """Build an A Painter Ant template: one run per input, its weight a walk."""
    return _program(truth_table).source


def _program(truth_table: str) -> TemplateLayout:
    """Build the shortest scan or corridor, or a constant origin with input resets."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # n enters black north; N stays put. S returns to the white origin
        # in both cases, so the next setter sees the same two neighbours; the
        # first ``nS`` visits the north cell on every row, so the box is one.
        end = "p" if bit == "0" else ""
        return layout_fragments(("PnS", *((_INPUT, "S") * n), end))
    lookup = input_weights(truth_table, n)
    live = sum(map(bool, lookup.weights))
    programs = [_folded_scan(lookup, k) for k in range(2, live)]
    for index in _indexes(lookup):
        programs += [
            _scan(index.outputs, index.weights, index.low),
            _corridor(index, n),
        ]
    return layout_fragments(min((p for p in programs if p is not None), key=_size))


def _folded_scan(lookup: WeightedLookup, k: int) -> list[TemplateToken] | None:
    """Lay the folded scan out with ``k`` level inputs."""
    return gathered(*lookup, _INPUT, k)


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


def _scan(table: str, weights: Sequence[int], low: int = 0) -> list[TemplateToken]:
    """Keep the sum in the ant's column, then walk it past one white cell A.

    The pass starts on Q (0,0), whose colour is the last answer, and erases
    it.  Whites at (1,0) (A), (-1,0) and (-1,1) are painted by paired moves
    (``wW`` ...), which step once whatever the colour, so each pass repaints the
    same cells.  Row 1 is the lane: the ant walks to the start, ``2 + P`` for
    P the positive weights, or past it to the far column a negative weight
    reaches and back, so the box is the same on every row.  Each input is a gadget
    (:func:`_step`) that leaves no paint and moves the ant west by its weight
    on a one.  The ant then walks west to the wall at (-1,1); a letter ``N``
    after the step that brings the ant under A lifts it onto A when its sum
    answers 1, and it walks on in row 0 to the wall at (-1,0).  ``eNPw`` takes
    both resting cells to Q, white for a one.
    """
    start = 2 + sum(weight for weight in weights if weight > 0)
    far = negative = 0
    for weight in weights:
        far = max(far, negative + (1 if weight > 0 else -weight))
        negative -= min(weight, 0)
    far += start
    # The first input's gadget steps east once on every row if its weight is
    # above 0; the walk goes only further.
    reach = start + (weights[0] > 0)
    walk = "e" * (far - 1) + "w" * (far - start) if far > reach else "e" * (start - 1)
    out: list[TemplateToken] = ["pwWPsSPeneEPs" + walk]
    for weight in weights:
        out += _step(weight)
    end = start - low

    def one(x: int) -> bool:
        at = start - x - low
        return 0 <= at < len(table) and table[at] == "1"

    letters = "".join("w" + "N" * one(x + 1) for x in range(1, end))
    out.append(letters + "weNPw")
    return out


def _step(weight: int) -> list[TemplateToken]:
    """One input on the lane, its paint erased: a one moves ``weight`` west.

    A zero climbs; ``p`` clears a one's start, so after ``S`` and a step the
    zero alone is blocked by its own start and the one walks; the zero steps
    back and clears it.  Weight 0 only climbs and returns.
    """
    if weight > 0:
        return ["P", _INPUT, "pSe" + "w" * (weight + 1) + "Wp"]
    if weight < 0:
        return ["P", _INPUT, "pSw" + "e" * (1 - weight) + "Ep"]
    return ["P", _INPUT, "Sp"]


def _corridor(index: SignedSum, n: int) -> list[TemplateToken] | None:
    """Walk a white corridor over the answers, or None with a weight below 0.

    From Q, the pass start, the build paints walls at (0,1) and (0,-2) and the
    corridor westward from (-1,-1) on row -1, its answers on row 0; row -2 is
    the lane.  Each input is ``n`` (into the lane) or ``N`` (blocked), then
    ``E`` by its weight, which only the corridor allows, then ``SN``.  ``S``
    then drops a one onto its answer, ``n`` lifts a zero into the lane and ``s``
    drops the one to row 1; both walk east to the walls, and ``SEnEPss`` takes
    them to Q, white for a one.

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
    out: list[TemplateToken] = ["psSPnnnNPwsSP" + cells]
    for weight in weights:
        out += [_INPUT, "E" * weight + "SN"]
    return [*out, "Sns" + "e" * (len(answers) - 1) + "SEnEPss"]


def a_painter_ant_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _program(request.table)
