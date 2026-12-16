"""OwO Boolean program generator: an unnested ``/`` index builder and pair dispatch.

A constant table reads and discards all ``n`` inputs into cell 0, increments all
7 cells 48 times plus one extra step to cell 1 (holding 49 = ``'1'``), optionally
decrements for ``'0'``, prints, and halts.

Otherwise the last essential input ``b`` picks a row within a pair and the
others index the ``T/2`` pairs. Cells: ``c0`` the index, ``c1`` K (prints
``'1'``, or ``'0'`` after one ``-``), ``c2``/``c3`` print ``b`` and ``1-b``
(swapped when ``10`` pairs outnumber ``01``), ``c4`` a zero flag, ``c5`` the
read cell, ``c6`` spare. Each index input reads into ``c5``, subtracts 48, and
skips ``2^(m-2-i)`` laps that add one to ``c0`` and undo the arrival on c1-c4
(only on c4 in a block of 256 or more: c1-c3 are printed mod 256); ``b`` skips
one lap that moves the answer cells. Dispatch tests ``c0`` per pair: nonzero
decrements it, walks to the flag and jumps over the pair's print+halt leaf;
zero jumps into the leaf. Each lap passes all seven cells, so a pair costs two
laps. A wider group needs a ``/`` test among its leaves, and the miss path's
flag hop lands just past that ``/``.
Generated programs never decrement 0 and pair every ``/`` strictly forward.

Size:
    Linear in ``T = 2^n``: worst ``63T/4 + 51n + 430`` characters through
    n=9 and ``57T/4 + 51n + 1198`` from n=10 (8-char laps in blocks of 256
    or more), attained with every input essential and tied ``01``/``10``
    pairs.  n=4 parity: 886 chars; n=14 random 1847: 231,206 chars (down
    from 255,014).
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

# Seven cells to 48, then c0 to 0 and the pointer to K.
_SETUP = ">" * 336 + "-" * 48 + ">-"
# After the answer cells: the flag to 0, the pointer on the read cell c5.
_SETUP_END = ">" + "-" * 49 + ">"
# Answer cells (b, 1-b): stored 47 and 48 by setup; the lap from c5 passes
# c6, c0 and K first, then adds 1 to the b-cell and takes 1 from the other.
_B_CELL = (">--", ">")
_NOT_B_CELL = (">-", ">--")
# From c5: c0 +1, K, both answer cells and the flag kept.
_LAP = ">>>->->->->"
# The same, K and answer cells left +1.
_BIG_LAP = ">>>>>>->"
# From c0: c0 -1, K and answer cells kept, stop on the flag.
_DEC = "->->->->-"
# From the flag back to c0, undoing its arrival.
_TAIL = ">>>-"


def _laps(k: int) -> str:
    """``k`` laps from c5 adding ``k`` to c0, the flag kept at 0.

    K and the answer cells are only printed (``.`` prints the low byte),
    never tested, so a block whose arrivals wrap to 0 leaves them: 8 chars
    a lap, not 11.  Smaller blocks undo each lap, keeping n<=9 unchanged.
    """
    return (_LAP if k % 256 else _BIG_LAP) * k


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    if not used:
        suffix = ".!" if truth_table[0] == "1" else "-.!"
        return "," * n + ">" * 337 + suffix

    m = len(used)
    reduced = read_at(truth_table, used, n)
    pairs = [reduced[i : i + 2] for i in range(0, len(reduced), 2)]
    # The nearer answer cell serves the more frequent of 01 and 10.
    swap = pairs.count("10") > pairs.count("01")
    near, far = ("10", "01") if swap else ("01", "10")
    leaf = {"00": ">-.!", "11": ">.!", near: ">>.!", far: ">>>.!"}
    cells = (_NOT_B_CELL, _B_CELL) if swap else (_B_CELL, _NOT_B_CELL)
    setup = _SETUP + "".join(c[0] for c in cells) + _SETUP_END
    bump = ">>->-" + "".join(c[1] for c in cells) + ">->"
    rank = {pos: i for i, pos in enumerate(used)}
    parts = [setup]
    for pos in range(n):
        r = rank.get(pos)
        if r is None:
            parts.append(",")
        elif r < m - 1:
            parts.append("," + "-" * 48 + "/" + _laps(1 << (m - 2 - r)) + "/")
        else:
            parts.append("," + "-" * 48 + "/" + bump + "/")
    parts.append(">>-")
    parts.extend(f"/{_DEC}/{leaf[p]}/{_TAIL}" for p in pairs[:-1])
    parts.append(leaf[pairs[-1]])
    return "".join(parts)


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
