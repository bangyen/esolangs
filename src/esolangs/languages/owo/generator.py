"""OwO Boolean program generator: four answer cells rewritten by one lap a chunk.

The last two inputs the table reads pick a row within a chunk of four and
the others index the ``M = T/4`` chunks.  Cells: ``c0`` the chunk index,
``c1``-``c4`` the chunk's answers as digits, ``c5`` spare, ``c6`` reads the
index inputs.  Laps joined by ``/`` then start and end on ``c0``, each taking
one off it.  At 0 a ``/`` jumps past the next one, skipping a lap and landing
inside the one after, which leaves ``c0`` at 0 since ``-`` keeps a 0.  So index
``i`` runs laps ``1..i, i+2, i+4, ...``, and a cell holds ``V[i]`` plus a
constant when lap ``j`` adds ``V[j+1] - V[j-1]``: at most 1, which the arrival
gives.  A last lap that keeps the answers brings both parities together.
Long tables count the index up in dry passes of the source (:func:`_rows`).

``-`` on 0 must keep it: the page's own ``INCA`` counts right only then.

The first index input is read into ``c0``, 48 of the index already, and more is
added by laps that keep the answers.  Each other one skips a run of ``-``.

A weighted sum of the inputs, of either sign, that decides the table is the
index instead, and a chunk one answer (majority at n=12: 16,637 -> 1,340 chars).

A table few states answer also races a walk on three cells (:func:`_walk`):
n=12 two adjacent ones 16,636 -> 2,605 chars.

Size:
    Linear in ``T = 2^n``: n=4 parity: 614 chars;
    n=14 random 1847: 62,820 chars.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    read_at,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Answers in a chunk.
_CELLS = 4
_DIGIT = 48
#: From c0 to c0, or c6 to c6, less the cells named: the answers kept.
_KEEP = ">-" * _CELLS
_READ = "," + "-" * _DIGIT
#: Back one cell, six on.
_BACK = ">-" * 6
#: Empties a cell a dry pass left at most 3 in.
_CLEAR = "---"
#: Inputs from which a dry pass counts higher than ``_CLEAR`` lowers.
_LEAST = 6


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


def _cells(added: list[int], *, indexed: bool, least: int = 0) -> tuple[str, int]:
    """Return the start, from and to ``c0``, and the height it leaves there.

    Each answer cell starts what is ``added`` later short of its digit, or 256s
    above, which ``.`` ignores.  ``indexed`` is whether :func:`_index` follows.
    """
    # The walk to c6 and the last step to the answer add one each.
    start = [_DIGIT - 1 - indexed - extra for extra in added]
    height = top = max(start)
    while height < least:
        height += 256
    # c5 and c6 only have to stay off 0.
    lowered = "".join(">" + "-" * (top - value) for value in start)
    return ">" * (7 * height - 7) + lowered + ">>>", height


def _index(reads: Sequence[str], weights: Sequence[int]) -> str:
    """Take each input's weight off ``c0``, a negative one's where it is 0."""
    if not reads:
        return ""
    out = [">" * 6]
    for read, weight in zip(reads, weights, strict=True):
        # Under a negative weight a 1 clears itself, whose ``/`` skips the
        # step a 0 lands on.
        test = "/>" if weight > 0 else "/-/>"
        out += [read, test, "-" * (abs(weight) + 1), _KEEP, ">>/"]
    return "".join(out) + ">-"


def _split(table: str) -> list[str]:
    """Return the table's rows, four a chunk."""
    return [
        table[at : at + _CELLS].ljust(_CELLS, table[-1])
        for at in range(0, len(table), _CELLS)
    ]


def _chosen(select: Sequence[str]) -> str:
    """Walk to the chunk's answer; each read is where the pointer stands."""
    # The first choice moves two cells, the second one.
    return "".join(
        f"{read}/{'>' * (len(select) - at)}/" for at, read in enumerate(select)
    )


def _chunked(table: str, reads: list[str]) -> str:
    """Return the program up to its answer, four rows a chunk."""
    chunks = _split(table)
    count = len(chunks)
    bits = count.bit_length() - 1
    index, select = reads[:bits], reads[bits:]
    if not index:
        out = [_cells([-int(digit) for digit in chunks[0]], indexed=False)[0]]
    else:
        # The first input adds its digit to c0, the others take theirs off.
        halves = zip(chunks[: count // 2], chunks[count // 2 :], strict=True)
        laps, added = _chain([chunk for pair in [*halves][::-1] for chunk in pair])
        spare = count - 2 - _DIGIT
        out = [_cells(added, indexed=len(index) > 1)[0], index[0][:-_DIGIT]]
        out += ["-" * -spare, (_KEEP + ">>>") * spare]
        out += [_index(index[1:], [1 << j for j in range(bits - 1, 0, -1)]), laps]
    return "".join(out) + _chosen(select)


def _summed(summed: SignedSum, reads: list[str]) -> str:
    """Return the program up to its answer, the sum its index, an answer a chunk."""
    most = len(summed.outputs) - 1
    laps, added = _chain([bit * _CELLS for bit in reversed(summed.outputs)])
    cells, height = _cells(added, indexed=True, least=most)
    # c0 is the last chunk's before a read.
    return cells + "-" * (height - most) + _index(reads, summed.weights) + laps


def _rows(table: str, reads: list[str], ended: str) -> str | None:
    """Return the program whose laps count its cells up before it reads.

    Every lap adds one to ``c5`` and ``c6``.  The source is a loop, so two dry
    passes, starting a cell apart, leave the chunk count in the cell both reach.
    The third pass counts on that one.  A dry pass meets each ``/`` before a read
    on a 0, which skips to the next: it runs only the steps a 1 would take.
    """
    if len(reads) < _LEAST:
        return None
    index, select = reads[:-2], reads[-2:]
    # The first choice steps back one cell, the second on two, the end two more.
    chunks = [c[2] + c[0] + c[3] + c[1] for c in reversed(_split(table))]
    laps, added = _chain(chunks)
    goal = [_DIGIT - 1 - extra for extra in added]
    goal[0] += len(_CLEAR) - 1
    most = max(goal)
    # The last cell a dry pass reached and this one answers in holds half a count.
    lowered = [(len(chunks) // 2 + most - goal[0]) % 256, *(most - g for g in goal[1:])]
    out = ["/>->-", (">-" + _CLEAR) * 3, ">->-", ">" * (7 * most)]
    out += [">-" + "-" * less for less in (most + 1, *lowered)] + [">->-"]
    for at, read in enumerate(index, 1):
        weight = 1 << (len(index) - at)
        out += [read, "/>", "-" * (weight + 1), _KEEP, ">->-/"]
    out += [">-", laps, ">", _CLEAR, "/", _BACK, select[0], "/", _BACK, "/", select[1]]
    out += ["/>->", _CLEAR, "/>-", ended, "/>->", _CLEAR]
    # From one cell to the next, then from there back to the one below them.
    out += ["/>->->/>->->->", _CLEAR]
    return "".join(out)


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


def owo(truth_table: str) -> str:
    """Build an OwO program printing ``truth_table[row]`` for ASCII ``0``/``1``."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    stops = [-1, *used]
    reads = ["," * (at - before - 1) + _READ for before, at in pairwise(stops)]
    programs = [_chunked(table, reads)]
    if used and (summed := signed_sum(table, len(used))) is not None:
        programs.append(_summed(summed, reads))
    # Trailing inputs the table ignores are read into the index cell or a spent one.
    ended = "," * (n - 1 - stops[-1]) + ">.!"
    programs = [program + ended for program in programs]
    if (dry := _rows(table, reads, ended)) is not None:
        programs.append(dry)
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
    return min(programs, key=len)


def owo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return owo(request.table)
