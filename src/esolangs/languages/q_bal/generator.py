r"""Q-BAL Boolean program generator: shift the table by the row.

A short table is one attachment, run once: ``N/2^(in\w+...+in)|2->out``.  ``N`` is
the integer whose bit ``r`` is row ``r`` of the table; each ``in`` pops one input
line, weighted by its place in the row, so the exponent is the row and ``|2`` keeps
the answer bit.  An ignored input is read as ``in\0`` and takes no place.

From nine inputs or so the table is a string, six rows a character, and a loop
drops one for every six of the row (:func:`_packed`).

Inputs whose signed weights sum to the answer's place share one shorter table; an
input of negative weight is read as ``(1-in)``: a < b at n=12, 1,317 -> 114 chars
(2026-12-26).
A table few states answer walks them, one step's line queued an input in ``;``
(:mod:`.walk`).

Size:
    Theta(T) characters.  n=4 parity: 33 chars, n=10 random 1847: 287 chars.

Decisions:
    The screening probe's decision tree (a relative branch ``; + k \ (in != 0)
    -> ;`` per node) emits 38,136 chars at n=10; the integer needs no branch.
    Every operator group here reads the same under the conventional order of
    operations, so the literal "^ \ / | + -" order is not load-bearing.
"""

from collections.abc import Sequence

from esolangs.generation.projection import input_weights, signed_lookups
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.q_bal.walk import walked
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer


def _place(weights: Sequence[int]) -> str:
    """Sum the weights whose inputs match their sign."""
    return "+".join(
        ("(1-in)" if weight < 0 else "in")
        + (f"\\{abs(weight)}" if abs(weight) != 1 else "")
        for weight in weights
    )


def _lookup(weights: Sequence[int], table: str) -> str:
    """Print the entry at the sum of the weights whose inputs match their sign."""
    return f"{format_integer(int(table[::-1], 2))}/2^({_place(weights)})|2->out"


def _packed(weights: Sequence[int], table: str) -> str:
    """Drop a character of a string for every six rows, then shift the last one.

    The string opens with a spare character, as one is dropped before the first
    test.  ``r`` ends at -6 to -1, and ``-1-r`` is the row's bit.  Bits above the
    six do not matter, so two characters stand in for the backquote and DEL.
    """
    rows = (table[at : at + 6].ljust(6, "0") for at in range(0, len(table), 6))
    text = "".join(chr(64 + int(row, 2)) for row in rows).replace("`", " ")
    return "\n".join(
        [
            f'Q x="0{text.replace(chr(127), "?")}"',
            "Q r",
            f"{_place(weights)}->r",
            "r-6+0\\x->r",
            ";-2\\(*r>=0)->;",
            "x/2^(0-1+r)|2->out",
        ]
    )


def _constant(table: str, n: int) -> str | None:
    """Read every input and print the one answer, if there is one."""
    if len(set(table)) > 1:
        return None
    return f"{'1+' * int(table[0])}0\\({'+'.join(['in'] * n)})->out"


def q_bal_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the lookups, the walk and a constant."""
    table = request.table
    n = len(table).bit_length() - 1
    plain = input_weights(table, n)
    lookups = [plain, *signed_lookups(plain)]
    programs = [write(*lookup) for lookup in lookups for write in (_lookup, _packed)]
    programs += filter(None, (walked(table), _constant(table, n)))
    return min(programs, key=len)
