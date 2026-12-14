"""OwO Boolean program generator: unnested ``/`` index builder and linear dispatch.

A constant table reads and discards all ``n`` inputs into cell 0, increments all
7 cells 48 times plus one extra step to cell 1 (holding 49 = ``'1'``), optionally
decrements for ``'0'``, prints, and halts.

For ``1 <= m <= 3`` essential inputs, setup initializes ``(c0, c1, c2, c3) =
(0, 48, 49, 0)`` and leaves pointer at ``c4``. Each essential input reads an
ASCII bit into ``c4``, subtracts 48, and uses one unnested ``/`` to skip
``2^(m-1-i)`` copies of ``>>>>>>->`` when 0; when 1, each copy increments all
cells except ``c3`` (kept at 0), leaving ``(c0, c1, c2) = (s, 48+s, 49+s)`` for
row index ``s`` and ``c4 >= 2`` so the closing ``/`` never fires. Ignored reads
overwrite ``c4``. Linear dispatch checks ``c0 == 0`` at each row: nonzero falls
through to decrement ``(c0, c1, c2)`` and jump over the print+halt block via
``c3 == 0``; zero jumps straight into ``>-.!`` (``'0'``) or ``>>-.!`` (``'1'``).

From ``m >= 4`` essential inputs (:func:`_packed`, ``[ablations.packed_tail]``),
``s_hi`` indexes ``T/2`` pairs while the last essential input ``b`` adjusts two
of four answer cells ``(47, 48, 47, 48) + s_hi`` to ``(47+b, 48-b, 47, 48)``,
swapping the ``01/10`` and ``00/11`` cell pairs whenever ``00/11`` pairs
outnumber ``01/10`` pairs. Generated programs never decrement 0 and pair every
``/`` strictly forward.

Size:
    Linear in ``T = 2^n``: worst ``30T + 51n + 416`` (``n=1..3``),
    ``18T + 51n + 431`` (``n>=4``) characters; n=4 parity: 903 chars
    (down from 1,093); n=14 random 1847: 291,783 chars (down from 484,488).
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

# Set all 7 cells to 48, zero c0, leave c1=48, c2=49, zero c3, move to c4.
_SETUP = ">" * 336 + "-" * 48 + ">->>" + "-" * 49 + ">"
# Set (c0..c6) = (0, 47, 48, 0, 49, 47, 48), pointer at c4.
_PACKED_SETUP = ">" * 334 + "->>" + "-" * 48 + ">-->->" + "-" * 49 + ">"
# From c4, increment all cells except c3 (kept at 0) and return to c4.
_ADD_ONE = ">>>>>>->"
# From c0, decrement c0, c1, c2 and move to c3 (0).
_DEC_AND_SKIP = "->-->-->-"
# Return from c3 to c0 while decrementing c5, c6 and undoing moves.
_PACKED_TAIL = ">->-->-->-"
# From c4, bump c1 (+1) and c2 (-1) or c5 (+1) and c6 (-1) when b == 1.
_BUMP_VAR = ">->->->>-->->-/"
_BUMP_CONST = ">>-->->->->->-/"


def _flat(n: int, m: int, used: list[int], reduced: str) -> str:
    used_rank = {pos: i for i, pos in enumerate(used)}
    parts: list[str] = [_SETUP]
    for pos in range(n):
        rank = used_rank.get(pos)
        if rank is None:
            parts.append(",")
            continue
        weight = 1 << (m - 1 - rank)
        parts.append("," + "-" * 48 + "/" + _ADD_ONE * weight + "/")
    parts.append(">>>-")
    for bit in reduced[:-1]:
        out = ">-.!" if bit == "0" else ">>-.!"
        parts.append(f"/{_DEC_AND_SKIP}/{out}/>>>>-")
    parts.append(">-.!" if reduced[-1] == "0" else ">>-.!")
    return "".join(parts)


def _packed(n: int, m: int, used: list[int], reduced: str) -> str:
    # ([ablations.packed_tail])
    pairs = [reduced[i : i + 2] for i in range(0, len(reduced), 2)]
    const_pairs = sum(p in ("00", "11") for p in pairs[:-1])
    swap = const_pairs > len(pairs[:-1]) // 2
    bump = _BUMP_CONST if swap else _BUMP_VAR
    out_map = (
        {"00": ">.!", "11": ">>.!", "01": ">>>>>.!", "10": ">>>>>>.!"}
        if swap
        else {"01": ">.!", "10": ">>.!", "00": ">>>>>.!", "11": ">>>>>>.!"}
    )

    used_rank = {pos: i for i, pos in enumerate(used)}
    parts: list[str] = [_PACKED_SETUP]
    for pos in range(n):
        rank = used_rank.get(pos)
        if rank is None:
            parts.append(",")
        elif rank < m - 1:
            weight = 1 << (m - 2 - rank)
            parts.append("," + "-" * 48 + "/" + _ADD_ONE * weight + "/")
        else:
            parts.append("," + "-" * 48 + "/" + bump)
    parts.append(">->->-")
    parts.extend(
        f"/{_DEC_AND_SKIP}/{out_map[pair]}/{_PACKED_TAIL}" for pair in pairs[:-1]
    )
    parts.append(out_map[pairs[-1]])
    return "".join(parts)


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    if not used:
        suffix = ".!" if truth_table[0] == "1" else "-.!"
        return "," * n + ">" * 337 + suffix

    m = len(used)
    reduced = read_at(truth_table, used, n)
    if m < 4:
        return _flat(n, m, used, reduced)
    return _packed(n, m, used, reduced)


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
