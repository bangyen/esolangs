"""Unlambda Boolean program generator: the reads drop all outputs but one.

Three programs race:

- Weighted list: a read is ``k`` on a 1 and ``i`` on a 0, repeated its input's
  weight over by a numeral and applied to the rest, so each drops that many
  outputs and a printer meets the one at the sum.  The weights are the row
  number's bits, or :func:`~esolangs.generation.projection.signed_lookups`'
  where few sums settle the answer; a negative one's read drops on a 0.
- Pair list: ``K^j`` of a selector meets one character per two rows.
- Walk: a table few states answer repeats one step by a numeral.  A state is a
  function that picks its own entry, so the step picks the next state by it.

An ignored input is read past for four characters.

Size:
    At most T+35n-2 characters from n=3, the pair list's length.
    n=10 random 1847: 1,372 chars, n=12 random 1847: 4,514 chars.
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
#: ``e -> `kv (.0 (e (`?1 s) (`?0 i e) (s P e)))``, P printing 1 and exiting on
#: any argument: else ``.0`` prints 0 and ``kv`` absorbs every later element.
#: Both ``?`` tests settle while the selector is built, on the last bit.
_PAIR_SELECT = "``s`k`kv``s`k.0``s``s``si`k`?1s`?0i`s``s`ke.1"
#: The answer to rows 0 and 1 of a pair, as the element that gives it.
_PAIR_ELEMENT = {"00": "k", "01": "i", "10": "c", "11": "s"}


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


def _pair_list(rows: str, n: int, essential: Sequence[int]) -> str:
    """Apply ``K^j`` of a pair selector to one element per row pair.

    j is the row with its last input dropped, doubled at each earlier bit:
    ``j -> 2j + b`` is ``f -> f . f . K^b``.  ``K x y = x``, so each element
    peels one K until the selector meets element j.  Every element runs:
    O(T) steps.  ``rows`` indexes the ``essential`` inputs; every other one
    is read past, a trailing one in front of the first element.
    """
    gaps = [b - a - 1 for a, b in zip([-1, *essential], [*essential, n], strict=True)]
    index = ""
    for gap in gaps[:-2]:
        step = _READ_PAST * gap + _READ_K
        index = f"``s`k`{_TWICE}{index}{step}" if index else step
    elements = [_PAIR_ELEMENT[rows[r : r + 2]] for r in range(0, len(rows), 2)]
    return (
        "`" * len(elements)
        + (f"`{index}" if index else "")
        + _READ_PAST * (gaps[-2] + 1)
        + _PAIR_SELECT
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
    routes.append(_pair_list(read_at(truth_table, used, n), n, used))
    if found := machine(truth_table):
        routes.append(_walk(found, n))
    return min(routes, key=len)


def unlambda_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unlambda(request.table)
