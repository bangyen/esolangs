"""Unlambda Boolean program generator: the reads drop all outputs but one.

Three programs race.  The weighted list: a read is ``k`` on a 1 and ``i`` on a
0, repeated its input's weight over by a numeral and applied to the rest, so
each drops that many outputs and a printer meets the one at the sum.  The
weights are the row number's bits, or
:func:`~esolangs.generation.projection.signed_lookups`' where few sums settle the
answer; a negative one's read drops on a 0.  The quad list: ``K^j`` of a selector
meets one element of one to five characters per four rows.  ``K^j`` is one step
an input, or one level, read and doubled, repeated by a numeral; the level reads
again at each application because ``d`` holds its read unevaluated (the page:
"d as a function simply takes two arguments and applies the first to the second"
and "While d has only one argument, that argument is not evaluated.").
The walk: a table few states answer repeats one step by a numeral.  A state is a
function that picks its own entry, so the step picks the next state by it.

An ignored input is read past for four characters, or twelve between the repeated
levels.

Size:
    At most 1.5T+35n+61 characters from n=3, the quad list's length.
    n=10 random 1847: 1,063 chars, n=12 random 1847: 3,526 chars.
    n=11 majority: 252 chars.
    A constant takes 4n+2 chars and 14n+2 machine steps.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Read a character, then what follows applies to ``i``.
_READ = "`@`d"
#: Read and ignore one character, returning the value of what follows.
_READ_PAST = "``@i"
#: Read one bit character and return ``k`` on ``'1'`` or ``i`` on ``'0'``; the
#: shortest of every reader with at most seven leaves after its ``@``.
_READ_K = "``@i```c`?1`sc`skk"
#: ``x -> READ (g x) (h x)``, before ``g`` and ``h``: the bit read is ``k`` or
#: `` `ki `` and chooses.
_CHOOSE = "``s``s``s`k@`k`d``c``s`?0c?1k"
#: ``f -> f . f``.
_TWICE = "``s``s`kski"
#: ``e -> e v``: run the printer ``e``, leaving ``v`` to absorb what follows.
_PRINT = "``si`kv"
#: The answers to four rows, as the element that gives them.
_QUAD_ELEMENT = {
    "0000": "v",
    "1000": "`ki",
    "0100": "k",
    "1100": "`kc",
    "0010": "`kk",
    "1010": "d",
    "0110": "`ks",
    "1110": "s",
    "0001": "?z",
    "1001": "`sv",
    "0101": "?1",
    "1101": "``ssk",
    "0011": "?0",
    "1011": "i",
    "0111": "c",
    "1111": "`sk",
}
#: ``?0`` and ``?1`` compare the last bit; past a trailing ignored input, which
#: replaces the character, these answer the same without it.
_QUAD_BLIND = {"0011": "``sik", "0101": "``s`skk"}
#: The four tests: ``test e P v`` runs P if element ``e`` answers 1 in that row.
#: The second holds a continuation of its own application, so ``d`` delays it.
_QUAD_TESTS = ("``si`s``svc", "`d```sc`s`skk", "``s``scsk", "``s`k``sssk")
#: ``test -> e -> kv (.0 (test e P v))``, the test written between: P prints 1
#: and exits, else ``.0`` prints 0 and ``kv`` absorbs every later element.
_QUAD_SELECT = ("``s`k`kv``s`k.0``s``s", "`k``s`ke.1`kv")


def _times(count: int) -> str:
    """Return ``f -> f . f . ...``, ``count`` of them.

    ``S (S (K S) K)`` composes one more ``f``; ``S (K a) b`` multiplies.
    """
    if count < 3:
        return ["i", _TWICE][count - 1]
    if count % 2:
        return "``s``s`ksk" + _times(count - 1)
    return f"``s`k{_TWICE}{_times(count // 2)}"


def _weighted_list(lookup: WeightedLookup) -> str:
    """Apply ``K^sum`` of a printer to the outputs; ``v`` absorbs the later ones."""
    reads = ""
    for weight in lookup.weights:
        read = _READ_K.replace("?1", "?0") if weight < 0 else _READ_K
        if abs(weight) > 1:
            read = f"`{_times(abs(weight))}{read}"
        reads += "`" + read if weight else _READ_PAST
    outputs = "".join("." + bit for bit in lookup.table)
    return "`" * len(lookup.table) + reads + _PRINT + outputs


#: ``g -> x -> g (g (K^b x))`` for the bit b read when it is applied: ``S A B``
#: with ``A = g -> S (K (g . g))`` and B a promise of ``K READ_K``.
#: The page (page.wiki line 32): "d as a function simply takes two arguments and
#: applies the first to the second" and "While d has only one argument, that
#: argument is not evaluated."  So ```d`k READ_K`` holds the read unevaluated and
#: each application of it reads again: one input per level.
_LEVEL = f"``s``s`ks``s`kk{_TWICE}`d`k{_READ_K}"
#: ``g -> @ (K g)``: read one input past, then go on with ``g``.
_SKIP = "``s`k@k"


def _looped_index(gaps: Sequence[int]) -> str | None:
    """Return the quad list's index as one level ``_LEVEL`` repeated.

    The index inputs' levels are alike, so a numeral applies ``_LEVEL`` once for
    each: ``N F i`` reads them in order and doubles at each, F reading when it
    is applied.  Ignored inputs between them split the levels into runs:
    ``(f -> N_k f (G (.. N_1 f i))) F``, ``_SKIP`` the G of each.
    """
    if len(gaps) < 5:
        return None
    runs = [1]
    for gap in gaps[1:-3]:
        runs = [*runs, 1] if gap else [*runs[:-1], runs[-1] + 1]
    if len(runs) == 1:
        return f"``{_times(runs[0])}{_LEVEL}i"
    skips = [gap for gap in gaps[1:-3] if gap]
    body = f"``s{_times(runs[0])}`ki"
    for run, gap in zip(runs[1:], skips, strict=True):
        body = f"``s{_times(run)}" + "``s`k" + _SKIP * gap + body
    return f"`{body}{_LEVEL}"


def _quad_list(rows: str, n: int, essential: Sequence[int]) -> str:
    """Apply ``K^j`` of a selector to one element per four rows.

    j is the row with its last two inputs dropped, doubled at each earlier bit:
    ``j -> 2j + b`` is ``f -> f . f . K^b``, one step an input, or
    :func:`_looped_index` where shorter, a leading ignored input then read past
    in front.  ``K x y = x``, so each element
    peels one K until the selector meets element j.  Every element runs:
    O(T) steps.  ``rows`` indexes the ``essential`` inputs; every other one
    is read past, a trailing one in front of the first element.

    The last two inputs choose one of four tests.  A read's ``k`` or ``i``
    applied to ``k i`` is ``k`` or `` `ki ``, which picks the first or the second
    of two; ``S (S i (K a)) (K b)`` hands it such a two.
    """
    gaps = [b - a - 1 for a, b in zip([-1, *essential], [*essential, n], strict=True)]
    index = ""
    for gap in gaps[:-3]:
        step = _READ_PAST * gap + _READ_K
        index = f"``s`k`{_TWICE}{index}{step}" if index else step
    lead = ""
    looped = _looped_index(gaps)
    if looped and len(_READ_PAST * gaps[0] + looped) < len(index):
        lead, index = _READ_PAST * gaps[0], looped
    high, low = (f"``{_READ_PAST * gap}{_READ_K}ki" for gap in gaps[-3:-1])
    tests = [f"``s``si`k{_QUAD_TESTS[r + 1]}`k{_QUAD_TESTS[r]}" for r in (2, 0)]
    answers = _QUAD_ELEMENT | (_QUAD_BLIND if gaps[-1] else {})
    elements = [answers[rows[r : r + 4]] for r in range(0, len(rows), 4)]
    return (
        lead
        + "`" * len(elements)
        + f"`{index}"
        + f"```{high}{''.join(tests)}{low}".join(_QUAD_SELECT)
        + _READ_PAST * gaps[-1]
        + "".join(elements)
    )


def _walk(found: Machine, n: int) -> str:
    """Repeat ``s -> READ (s a_0 a_1 ..) (s c_0 c_1 ..)`` over the inputs.

    The state ``s`` selects among the states that follow each on a 0 and on a
    1, and the bit read selects between the two.  State j drops the j entries
    before its own and then the rest.
    """
    width = len(found.answers)

    def state(j: int) -> str:
        rest = width - 1 - j
        return "`k" * j + ("``s`kk" * (rest - 1) + "k" if rest else "i")

    step = _CHOOSE
    for half in found.moves:
        # A move that no row takes goes to the start.
        step += "``s" * width + "i" + "".join("`k" + state(j or 0) for j in half)
    answers = "".join(f".{int(bool(answer))}" for answer in found.answers)
    applied = "`" * (width + 1)
    return f"{applied}``{_times(n)}{step}{state(found.start)}{answers}v"


def unlambda(truth_table: str) -> str:
    """Return an Unlambda program: ``n`` ``0``/``1`` characters in, the answer out."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    if not used:
        # Each read forces the next promise; the final flag applies the printer.
        return _READ * n + f".{truth_table[0]}"
    places = tuple(1 << k for k in reversed(range(n)))
    routes = [
        _weighted_list(lookup)
        for lookup in (
            WeightedLookup(places, truth_table),
            *signed_lookups(input_weights(truth_table, n)),
        )
        if len(lookup.table) <= len(truth_table)
    ]
    if len(used) > 2:
        routes.append(_quad_list(read_at(truth_table, used, n), n, used))
    if found := machine(truth_table):
        routes.append(_walk(found, n))
    return min(routes, key=len)


def unlambda_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unlambda(request.table)
