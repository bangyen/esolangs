"""OwO Boolean program generator: four answer cells rewritten by one lap a chunk.

A constant table reads its inputs into cell 0 and prints a cell counted to
``'1'`` (one ``-`` for ``'0'``).

Otherwise the last two essential inputs pick a row within a chunk of four and
the others index the ``M = T/4`` chunks.  Cells: ``c0`` the chunk index,
``c1``-``c4`` the chunk's answers as digits, ``c5`` spare, ``c6`` reads the
index inputs.  Laps joined by ``/`` then start and end on ``c0``, each taking
one off it.  At 0 a ``/`` jumps past the next one, skipping a lap and landing
inside the one after, which leaves ``c0`` at 0 since ``-`` keeps a 0.  So index
``i`` runs laps ``1..i, i+2, i+4, ...``, and a cell holds ``V[i]`` plus a
constant when lap ``j`` adds ``V[j+1] - V[j-1]``: at most 1, which the arrival
gives.  A last lap that keeps the answers brings both parities together.

``-`` on 0 must keep it: the page's own ``INCA`` counts right only then.

The index takes one of two forms, whichever is shorter.  The first input read
into ``c0`` is 48 of it already, and more is added by laps that keep the
answers; or every cell is raised past ``M``, the answers by 256 at a time,
which ``.`` ignores.  Each other index input skips a run of ``-``.

Interchangeable inputs share a weight instead: every one is an index input,
the index their sum, and a chunk one answer (majority at n=12: 23,665 ->
1,340 chars).

Size:
    Linear in ``T = 2^n``, worst ``11T/2 + 63n + 381`` characters from n=10,
    attained with every input essential.
    n=4 parity: 614 chars; n=14 random 1847: 91,360 chars
    (down from 255,014).
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Answers in a chunk.
_CELLS = 4
_DIGIT = 48
#: From c0 to c0, or c6 to c6, less the cells named: the answers kept.
_KEEP = ">-" * _CELLS
_READ = "," + "-" * _DIGIT


def _chain(chunks: list[str]) -> tuple[str, list[int]]:
    """Return the laps, from and to ``c0``, and what they add to each cell.

    A cell ends on that constant plus its digit in chunk ``c0``.
    """
    last = len(chunks) - 1
    digits = [[int(digit) for digit in chunk] for chunk in (*chunks, chunks[-1])]
    laps = [
        "".join(
            ">" + "-" * (1 - after + before)
            for before, after in zip(digits[j - 1], digits[j + 1], strict=True)
        )
        + ">>>--"
        for j in range(1, last + 1)
    ]
    added = [
        end - first - second
        for first, second, end in zip(digits[0], digits[1], digits[last], strict=True)
    ]
    return "/" + "/".join(laps) + "/" + _KEEP + ">>>/", added


def _build(
    reads: list[str],
    chunks: list[str],
    *,
    digit_index: bool,
    weights: list[int] | None = None,
) -> str:
    """Emit the program up to the answer's ``.``.

    ``digit_index`` starts the index from the first input's character.
    ``chunks`` are in input order.  With ``weights`` every read is an index
    read of that weight and a chunk is the answer at its sum.
    """
    count = len(chunks)
    bits = len(reads) if weights else count.bit_length() - 1
    index_reads, select = reads[:bits], reads[bits:]
    kept = index_reads[1:] if digit_index else index_reads
    # Every input but a leading digit takes its weight off the index.
    weights = weights or [1 << j for j in reversed(range(digit_index, bits))]
    order = [""] * count
    for at, chunk in enumerate(chunks):
        rest = at % (count >> 1) if digit_index else at
        index = count - 1 - (rest << digit_index)
        if digit_index:
            index -= 1 - at // (count >> 1)
        order[index] = chunk

    if bits:
        laps, added = _chain(order)
    else:
        laps, added = "", [-int(digit) for digit in chunks[0]]
    # The walk to c6 and the last step to the answer add one each.
    start = [_DIGIT - 1 - bool(kept) - extra for extra in added]
    height = max(start)
    if bits and not digit_index:
        while height < count - 1:
            height += 256
    # c5 and c6 only have to stay off 0.
    out = [">" * (7 * height - 7)]
    out += [">" + "-" * (max(start) - value) for value in start]
    out.append(">>>")
    if digit_index:
        spare = count - 2 - _DIGIT
        out += [index_reads[0][:-_DIGIT], "-" * -spare, (_KEEP + ">>>") * spare]
    elif bits:
        out.append("-" * (height - count + 1))
    if kept:
        out.append(">" * 6)
        for read, weight in zip(kept, weights, strict=True):
            # Under a negative weight a 1 clears itself, whose ``/`` skips the
            # step a 0 lands on.
            test = "/>" if weight > 0 else "/-/>"
            out += [read, test, "-" * (abs(weight) + 1), _KEEP, ">>/"]
        out.append(">-")
    out.append(laps)
    # The first choice moves two cells, the second one; each reads where it is.
    for at, read in enumerate(select):
        out += [read, "/", ">" * (len(select) - at), "/"]
    return "".join(out)


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    if not used:
        suffix = ".!" if truth_table[0] == "1" else "-.!"
        return "," * n + ">" * 337 + suffix

    reduced = read_at(truth_table, used, n)
    reads = [
        "," * (at - before - 1) + _READ
        for before, at in zip([-1, *used], used, strict=False)
    ]
    chunks = [
        reduced[at : at + _CELLS].ljust(_CELLS, "0")
        for at in range(0, len(reduced), _CELLS)
    ]
    body = _build(reads, chunks, digit_index=False)
    if len(chunks) > 1:
        body = min(body, _build(reads, chunks, digit_index=True), key=len)
    for shared, _, answers in signed_sums(input_weights(truth_table, n)):
        # Interchangeable inputs share a weight: the index is their sum and
        # each chunk one answer, which the first answer cell holds.
        steps = [weight for weight in shared if weight]
        sums = [bit * _CELLS for bit in answers]
        body = min(body, _build(reads, sums, digit_index=False, weights=steps), key=len)
    return body + "," * (n - 1 - used[-1]) + ">.!"


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
