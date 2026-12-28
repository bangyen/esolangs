"""Trill Gag template: the inputs pick weights, the weights walk to the answer.

Writing ``v`` for the queue's front: a nonzero ``v`` copies the ``v``
program values 2 apart from the pointer and moves it ``2v + 1``; a zero
moves it 1.  Inputs are queue items, 0 or 4, at odd positions.

- Pass 1: input i at 4 copies its band, ``w_i 0 0 0``, from where the
  pointer stands: ``off_i + 8k``, k the 1s before it, so a band holds one
  copy for every k.  A constant item copies ``11 0 0 1`` the same way.
- Pass 2: each copied weight moves the pointer ``2 w_i + 1`` over odd values,
  all 0 there, and its three zeros 1 each; the constant group's ``1`` reads
  the even value under the pointer, the table entry, at
  ``C + 12 * sum(m_i x_i)``, m odd and superincreasing (w_i = 6 (m_i - 1)).
- The zeros the weights copied shift the pointer by a multiple of 12, so the
  entry e is read alone 2 past a multiple of 12.  Every even value is 4 at 8
  mod 12, 0 at 2, 4, 6 and 10, and an entry at 0: there e = 4 repeats as
  ``[4]`` a lap and e = 5 as ``[4, 0]``, reading only those classes, never an
  entry or an odd value.  The program's length is a multiple of 12.

A nonzero front never stands on the last value, and the queue never
empties: neither of the page's open cases runs.

Size:
    ``12 sum(m)`` ~ 16T values and ``4 n^2`` band values and zeros: ``T``.
    n=4 parity: 1,074 chars, n=10 random 1847: 35,034 chars,
    n=12 random 1847: 134,154 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.trill_gag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: The entry for a 0 and a 1, and the constant group's weight: 11 mod 12.
_ENTRY = (5, 4)
_CONSTANT = 11


def trill_gag(truth_table: str) -> str:
    """Build a Trill Gag template printing the answer for ``truth_table``."""
    return _layout(truth_table).source


def trill_gag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through a typed backend request."""
    return _layout(request.table)


def _weights(n: int) -> list[int]:
    """m_i, the last input's 1: odd, each above the sum of those after it."""
    out, total = [], 0
    for _ in range(n):
        m = total + 1 + (total % 2 == 1)
        out.append(m)
        total += m
    return out[::-1]


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    m = _weights(n)
    cells: dict[int, int] = {}
    offset = lead = 1
    queue: list[str | InputSlot] = ["0 " * lead]
    for i in range(n):
        for k in range(i + 1):
            cells[offset + 8 * k] = 6 * (m[i] - 1)
        zeros = 8 * (i + 1) - 1
        queue += [_INPUT, " " + "0 " * zeros]
        offset += 1 + zeros
    for k in range(n + 1):
        cells[offset + 8 * k] = _CONSTANT
        cells[offset + 8 * k + 6] = 1
    # Odd, past the constant band, and putting the first read at 0 mod 12.
    tail = 8 * n - 1
    while (offset + 9 + tail + 2 * _CONSTANT + 3) % 12:
        tail += 2
    base = offset + 9 + tail + 2 * _CONSTANT + 3
    queue.append("4 " + "0 " * tail)
    for row, answer in enumerate(truth_table):
        bits = [row >> (n - 1 - i) & 1 for i in range(n)]
        cells[base + 12 * sum(w for w, b in zip(m, bits, strict=True) if b)] = _ENTRY[
            answer == "1"
        ]
    length = -(-(max(cells) + 2) // 12) * 12
    program = [
        cells.get(x, 4 if x % 12 == 8 else 0) if x % 2 == 0 else cells.get(x, 0)
        for x in range(length)
    ]
    return layout_fragments([*queue, "| ", " ".join(map(str, program))])
