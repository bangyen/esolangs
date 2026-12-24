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

Where the leading inputs leave only two tables, one such program finds which,
the other six cells are drained, and a second finds that bit in ``c6``, and so
on down a chain (three random 5-input tables xored: 11,404 -> 4,505 chars).

Interchangeable inputs share a weight instead: every one is an index input,
the index their sum, and a chunk one answer (majority at n=12: 23,665 ->
1,340 chars).

A table few states answer also races a walk on three cells (:func:`_walk`):
n=12 two adjacent ones 2,605 chars against 23,664.

Size:
    Linear in ``T = 2^n``, worst ``11T/2 + 63n + 381`` characters from n=10,
    attained with every input essential.
    n=4 parity: 614 chars; n=14 random 1847: 91,360 chars
    (down from 255,014).
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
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
    held: bool = False,
) -> tuple[str, int]:
    """Emit the program up to the answer, and what its cell is raised by.

    ``digit_index`` starts the index from the first input's character.
    ``chunks`` are in input order.  With ``weights`` every read is an index
    read of that weight and a chunk is the answer at its sum.  ``held``
    finds input 0 already in ``c6`` and takes off what the prologue added.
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
    height = floor = max(start)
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
        if held:
            kept = ["-" * (height + 1), *kept[1:]]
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
    return "".join(out), height - floor


def _bodies(truth_table: str, n: int, *, held: bool = False) -> list[tuple[str, int]]:
    """Return each form of a nonconstant table's program, up to its answer.

    ``held`` leaves out input 0's read, so it must be an index input.
    """
    used = essential_inputs(truth_table, n)
    reduced = read_at(truth_table, used, n)
    reads = [
        "," * (at - before - 1) + _READ
        for before, at in zip([-1, *used], used, strict=False)
    ]
    chunks = [
        reduced[at : at + _CELLS].ljust(_CELLS, "0")
        for at in range(0, len(reduced), _CELLS)
    ]
    forms = []
    if not held or len(used) > 2:
        forms.append(_build(reads, chunks, digit_index=False, held=held))
    if len(chunks) > 1 and not held:
        forms.append(_build(reads, chunks, digit_index=True))
    for shared, _, answers in signed_sums(input_weights(truth_table, n)):
        # Interchangeable inputs share a weight: the index is their sum and
        # each chunk one answer, which the first answer cell holds.
        steps = [weight for weight in shared if weight]
        sums = [bit * _CELLS for bit in answers]
        forms.append(_build(reads, sums, digit_index=False, weights=steps, held=held))
    trailing = "," * (n - 1 - used[-1])
    return [(body + trailing, excess) for body, excess in forms]


def _handed(body: str, excess: int) -> str:
    """Leave the answer's bit left of the pointer and six cells zero.

    Executed ``>`` enter the cells in turn, so none passes a seventh of the
    program's, plus the 49 a read leaves.
    """
    top = _DIGIT + 2 + body.count(">") // 7
    drain = (">" + "-" * top) * 6
    return body + ">" + "-" * (_DIGIT + excess) + drain + ">->-"


def _add(amount: int, away: int = 0) -> str:
    """Add ``amount`` to the cell ``away`` right of the pointer and come back.

    ``>-`` only moves; a ``>`` alone also counts one up, once a lap.
    """
    there, back = ">-" * (away % 7), ">-" * (-away % 7)
    if amount <= 0:
        return there + "-" * -amount + back
    lap = ">-" * 6 + ">"
    if not away % 7:
        return lap * amount
    return ">-" * (away % 7 - 1) + ">" + lap * (amount - 1) + back


def _walk(found: Machine, n: int) -> str:
    """Run ``found``: the state in one cell, the next one built in another.

    A read leaving 1 adds the state count to the state, ``x``.  The next
    state is then ``f(0)`` plus ``f(k) - f(k-1)`` for each ``k`` up to
    ``x``: a ``/`` pair runs each step while the cell, counted down once a
    step, is not 0.  It ends at 0, ready to be built in.
    """
    states = len(found.moves[0])
    here, there, read = 0, 1, 2
    out = [_add(found.start)]
    for stage in range(n):
        moves = [to for bit in (0, 1) for to in found.moves[bit]]
        if stage == n - 1:
            moves = [None if to is None else found.answers[to] for to in moves]
        # An unreachable move repeats the entry before it: no step to write.
        values = [int(moves[0] or 0)]
        for to in moves[1:]:
            values.append(values[-1] if to is None else int(to))
        out += [">-" * ((read - here) % 7), _READ, "/", _add(states, here - read), "/"]
        out += [">-" * ((here - read) % 7), _add(values[0], there - here)]
        for before, after in pairwise(values):
            if before != after:
                out += ["/", _add(after - before, there - here), "/"]
            out.append("-")
        out.append(">-" * ((there - here) % 7))
        here, there = there, here
    # 48 laps raise every cell by 48 and end where they began.
    return "".join(out) + ">" * (7 * _DIGIT) + ".!"


def _split(tables: tuple[str, ...]) -> list[str]:
    """Return the programs finding a bit, then each later table's by the last."""
    first, *middle, last = tables
    forms = _bodies(first, len(first).bit_length() - 1)
    program = min((_handed(*form) for form in forms), key=len)
    for table in middle:
        forms = _bodies(table, len(table).bit_length() - 1, held=True)
        if not forms:
            return []
        handed = (_handed(program + body, excess) for body, excess in forms)
        program = min(handed, key=len)
    forms = _bodies(last, len(last).bit_length() - 1, held=True)
    return [program + body for body, _ in forms]


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    if not essential_inputs(truth_table, n):
        suffix = ".!" if truth_table[0] == "1" else "-.!"
        return "," * n + ">" * 337 + suffix

    programs = [body for body, _ in _bodies(truth_table, n)]
    programs += [
        program for tables in split_chains(truth_table, n) for program in _split(tables)
    ]
    best = min(programs, key=len) + ">.!"
    if (found := machine(truth_table)) is None:
        return best
    return min(best, _walk(found, n), key=len)


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
