"""Trill Gag template: the inputs pick weights, the weights walk to the answer.

Writing ``v`` for the queue's front: a nonzero ``v`` copies the ``v``
program values 2 apart from the pointer and moves it ``2v + 1``; a zero
moves it 1.  Inputs are queue items, 0 or 4, at odd positions: 4 is the least
nonzero item the period-12 readout allows (``[setters]`` in language.toml).

- Pass 1: input i at 4 copies its band, ``w 0 0 0``, from where the pointer
  stands: ``off_i + 8k``, k the 1s before it, so a band holds one copy for
  every k, ``12 C(i, k + 1)``.  A constant item copies ``11 + 12 s_K  0 0 1``
  the same way, K the count of 1s.
- Pass 2: each copied weight moves the pointer ``2 w + 1`` over odd values,
  all 0 there, and its three zeros 1 each; the constant group's ``1`` reads
  the even value under the pointer, the table entry, at ``C + 12 j``.  The
  1s add ``2 rank + K``, rank the colex rank of the row's 1s among the
  K-sets, and ``s_K = cum_K - K // 2``, cum_K the rows with fewer 1s and K's
  parity, makes ``j = 2 (rank + cum_K) + K mod 2``: even K fill the even
  indices, odd K the odd ones, so ``j`` is a bijection onto ``[0, T)``.
- A table whose answer depends only on K (``_by_count``) has no weights and
  every ``s_K`` 0, so ``j = K`` and the table holds n + 1 entries.  Its
  inputs copy only zeros, so they need no bands of their own: one zero parts
  two inputs, and the last keeps its band's room, which holds every copy.
- The zeros the weights copied shift the pointer by a multiple of 12, so the
  entry e, at 2 mod 12, is read alone at 4.  Every other even value is 4 at
  10 mod 12 and 0 at 0, 4, 6 and 8: there e = 4 repeats as ``0 0 0 0 4`` at
  each lap boundary and e = 5 as ``1 0 0 0 4``, so the answer is the front,
  0 or 1, and nothing else in the queue varies; the program reads only
  those classes, never an entry or an odd value.  The program's
  length is a multiple of 12.

A nonzero front never stands on the last value, and the queue never
empties: neither of the page's open cases runs.

Size:
    ``12 T`` table values and ``4 n^2`` band values and zeros: ``T``; a
    counted table, ``48 n`` zeros and values.
    n=4 parity: 496 chars (counted; ranked 910), n=10 random 1847:
    26,819 chars, n=12 random 1847: 101,426 chars.
"""

from math import comb

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.trill_gag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: The entry for a 0 and a 1, and the constant group's weight: 11 mod 12.
_ENTRY = (4, 5)
_CONSTANT = 11


def trill_gag(truth_table: str) -> str:
    """Build a Trill Gag template printing the answer for ``truth_table``."""
    return _layout(truth_table).source


def trill_gag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through a typed backend request."""
    return _layout(request.table)


def _by_count(truth_table: str) -> bool:
    """Say whether the answer depends only on the count of 1s in the row."""
    seen: dict[int, str] = {}
    return all(
        seen.setdefault(row.bit_count(), answer) == answer
        for row, answer in enumerate(truth_table)
    )


def _lanes(n: int) -> list[int]:
    """s_K = cum_K - K // 2, cum_K the rows with fewer 1s and K's parity."""
    out, before = [], [0, 0]
    for k in range(n + 1):
        out.append(before[k % 2] - k // 2)
        before[k % 2] += comb(n, k)
    return out


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    return _built(truth_table, counted=_by_count(truth_table))


def _indices(n: int, *, counted: bool) -> tuple[list[int], list[int]]:
    """Each row's entry index j, and s_K for the constant copies.

    A 1 at input i after k 1s adds ``2 C(i, k + 1) + 1``, its band copy's
    share; ``counted`` makes every share 1 and every s_K 0, so j = K.
    """
    lanes = [0] * (n + 1) if counted else _lanes(n)
    out = []
    for row in range(1 << n):
        index = k = 0
        for i in range(n):
            if row >> (n - 1 - i) & 1:
                index += 1 if counted else 2 * comb(i, k + 1) + 1
                k += 1
        out.append(index + 2 * lanes[k])
    return out, lanes


def _built(truth_table: str, *, counted: bool) -> TemplateLayout:
    """The template; ``counted`` indexes by the count of 1s alone, with no bands."""
    n = len(truth_table).bit_length() - 1
    indices, lanes = _indices(n, counted=counted)
    cells: dict[int, int] = {}
    offset = lead = 1
    queue: list[str | InputSlot] = ["0 " * lead]
    for i in range(n):
        if not counted:
            for k in range(i + 1):
                # The rank's share of a 1 at input i after k 1s, 12 C(i, k + 1).
                cells[offset + 8 * k] = 12 * comb(i, k + 1)
        # One zero keeps the next input odd; the last input's copies end by
        # 8 n - 2 past it, short of the constant band.
        zeros = 1 if counted and i < n - 1 else 8 * (i + 1) - 1
        queue += [_INPUT, " " + "0 " * zeros]
        offset += 1 + zeros
    for k in range(n + 1):
        cells[offset + 8 * k] = _CONSTANT + 12 * lanes[k]
        cells[offset + 8 * k + 6] = 1
    # Odd, past the constant band, and putting the first read at 2 mod 12.
    tail = 8 * n - 1
    while (offset + 9 + tail + 2 * _CONSTANT + 3) % 12 != 2:
        tail += 2
    base = offset + 9 + tail + 2 * _CONSTANT + 3
    queue.append("4 " + "0 " * tail)
    for index, answer in zip(indices, truth_table, strict=True):
        cells[base + 12 * index] = _ENTRY[answer == "1"]
    length = -(-(max(cells) + 2) // 12) * 12
    program = [
        cells.get(x, 4 if x % 12 == 10 else 0) if x % 2 == 0 else cells.get(x, 0)
        for x in range(length)
    ]
    return layout_fragments([*queue, "| ", " ".join(map(str, program))])
