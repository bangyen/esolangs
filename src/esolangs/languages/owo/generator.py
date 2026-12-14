"""OwO Boolean program generator: unnested ``/`` index builder and linear dispatch.

A constant table reads and discards all ``n`` inputs into cell 0, increments all
7 cells 48 times plus one extra step to cell 1 (holding 49 = ``'1'``), optionally
decrements for ``'0'``, prints, and halts.

Otherwise, over ``m`` essential inputs, setup initializes ``(c0, c1, c2, c3) =
(0, 48, 49, 0)`` and leaves pointer at ``c4``. Each essential input reads an
ASCII bit into ``c4``, subtracts 48, and uses one unnested ``/`` to skip
``2^(m-1-i)`` copies of ``>>>>>>->`` when 0; when 1, each copy increments all
cells except ``c3`` (kept at 0), leaving ``(c0, c1, c2) = (s, 48+s, 49+s)`` for
row index ``s`` and ``c4 >= 2`` so the closing ``/`` never fires. Ignored reads
overwrite ``c4``. Linear dispatch checks ``c0 == 0`` at each row
``j = 0 .. 2^m - 2``: nonzero falls through to decrement ``(c0, c1, c2)`` and
jump over the print+halt block via ``c3 == 0``; zero jumps straight into
``>-.!`` (``'0'``) or ``>>-.!`` (``'1'``). Generated programs never decrement 0
and pair every ``/`` strictly forward.

Size:
    Linear in ``T = 2^n``: worst ``30T + 51n + 416`` characters from ``n=1``;
    n=4 parity: 1,093 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

# Set all 7 cells to 48, zero c0, leave c1=48, c2=49, zero c3, move to c4.
_SETUP = ">" * 336 + "-" * 48 + ">->>" + "-" * 49 + ">"
# From c4, increment all cells except c3 (kept at 0) and return to c4.
_ADD_ONE = ">>>>>>->"
# From c0, decrement c0, c1, c2 and move to c3 (0).
_DEC_AND_SKIP = "->-->-->-"


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    if not used:
        suffix = ".!" if truth_table[0] == "1" else "-.!"
        return "," * n + ">" * 337 + suffix

    m = len(used)
    reduced = read_at(truth_table, used, n)
    used_rank = {pos: i for i, pos in enumerate(used)}

    parts: list[str] = [_SETUP]
    for pos in range(n):
        rank = used_rank.get(pos)
        if rank is None:
            parts.append(",")
            continue
        weight = 1 << (m - 1 - rank)
        parts.append("," + "-" * 48 + "/" + _ADD_ONE * weight + "/")

    # Move c4 -> c5 -> c6 -> c0, restoring c0 = s.
    parts.append(">>>-")

    for bit in reduced[:-1]:
        out = ">-.!" if bit == "0" else ">>-.!"
        parts.append(f"/{_DEC_AND_SKIP}/{out}/>>>>-")
    parts.append(">-.!" if reduced[-1] == "0" else ">>-.!")
    return "".join(parts)


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
