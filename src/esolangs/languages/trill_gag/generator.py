"""Trill Gag template: the inputs pick weights, the weights walk to the answer.

Writing ``v`` for the queue's front: a nonzero ``v`` copies the ``v``
program values 2 apart from the pointer and moves it ``2v + 1``; a zero
moves it 1.  Inputs are queue items, 0 or 2, at odd positions: 1 would leave
an odd count of 1s on even positions (``[setters]`` in language.toml).

- Pass 1: input i at 2 copies its band, ``w 0``, from where the pointer
  stands: ``off_i + 4k``, k the 1s before it, so a band holds one copy for
  every k, ``18 C(i, k + 1)``.  The reader's items, all 2, copy the same way
  from bands indexed by K, the count of 1s: ``c_K`` and zeros, with one 1 at
  the odd place ``r_K``.
- Pass 2: each copied weight moves the pointer ``2 w + 1`` over odd values,
  all 0 there, and the zeros 1 each; the reader's ``1`` reads the even value
  under the pointer, the table entry, at ``B + 36 (rank + cum_K) + o``, rank
  the colex rank of the row's 1s among the K-sets.  K's lane, K mod 4, has the
  offset o, 0, 2, 18 or 20, and cum_K counts the rows with fewer 1s in it,
  so every row has its own entry, two in each 18 values.
- Pass 3: the zeros the weights copied bring the entry e, read alone, to 6 mod
  18.  Every even value is 6 at 16 mod 18 and 0 at 0, 6, 8, .., 14.  e = 6
  copies 0 0 0 0 0 6 and is a 0 at the period's end; those six zeros lead
  back to 6 at 6, so ``0 0 0 0 0 0 6`` repeats.  e = 7 has a 1 left there:
  ``1 0 0 0 0 0 6``, which copies the 0 at 0, and its 6 starts at 8 and ends
  over that 0.  So the answer is the front, 0 or 1, nothing else in the queue
  varies, and the program never reads 2 or 4 mod 18, the entries' places, or
  an odd value.  The program's length is a multiple of 18.
- The pointer at e fixes ``o - r_K - 2 K`` mod 12, so ``r_K`` is 1 more than
  ``o - 2 K`` mod 12: up to six items of 2 hold it.
- A table whose answer depends only on K (``_by_count``) has no weights and
  one entry a K.  Its inputs copy only zeros, so they need no bands of their
  own: one zero parts two inputs, and the last keeps its band's room, which
  holds every copy.  Its lanes need no balance, so they keep ``r_K`` at 1 or
  3, two items.

A nonzero front never stands on the last value, and the queue never
empties: neither of the page's open cases runs.

Size:
    ``9 T`` table values and ``4 n^2 + 48 n`` band values and zeros: ``T``;
    a counted table, ``42 n`` zeros and values.
    n=4 parity: 500 chars (counted; ranked 938), n=10 random 1847:
    21,582 chars, n=12 random 1847: 78,704 chars.
"""

from math import comb

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.trill_gag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: The readout, by rule for an even V: period 3 V, V at its last even place, the
#: entries V and V + 1 read at V and kept at 2, 4, .., V - 2, which the cycle
#: skips.  V = 4 packs one entry in 12 values, 6 two in 18, 8 three in 24; at
#: 8 the lanes are K mod 6, whose largest holds 1.27 T / 6 rows at n = 14.
_V = 6
_PERIOD = 3 * _V
#: Each lane's entry offset: two entries in each of the two periods of a rank.
_OFFSETS = (0, 2, _PERIOD, _PERIOD + 2)
#: A counted table's lanes by K mod 6: those with r_K 1 or 3.
_COUNTED_LANES = (0, 1, 2, 3, 3, 0)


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


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    return _built(truth_table, counted=_by_count(truth_table))


def _lanes(n: int, *, counted: bool) -> tuple[list[int], list[int]]:
    """Each K's lane, and cum_K, the entries fewer 1s put in it."""
    lanes = [_COUNTED_LANES[k % 6] if counted else k % 4 for k in range(n + 1)]
    out, before = [], [0] * 4
    for k, lane in enumerate(lanes):
        out.append(before[lane])
        before[lane] += 1 if counted else comb(n, k)
    return lanes, out


def _places(n: int, *, counted: bool) -> list[int]:
    """Each row's entry, in values past the first."""
    lanes, before = _lanes(n, counted=counted)
    out = []
    for row in range(1 << n):
        rank = k = 0
        for i in range(n):
            if row >> (n - 1 - i) & 1:
                rank += 0 if counted else comb(i, k + 1)
                k += 1
        out.append(2 * _PERIOD * (rank + before[k]) + _OFFSETS[lanes[k]])
    return out


def _built(truth_table: str, *, counted: bool) -> TemplateLayout:
    """The template; ``counted`` indexes by the count of 1s alone, with no bands."""
    n = len(truth_table).bit_length() - 1
    cells: dict[int, int] = {}
    offset = lead = 1
    queue: list[str | InputSlot] = ["0 " * lead]
    for i in range(n):
        if not counted:
            for k in range(i + 1):
                # The rank's share of a 1 at input i after k 1s, 18 C(i, k + 1).
                cells[offset + 4 * k] = _PERIOD * comb(i, k + 1)
        # One zero keeps the next input odd; the last input's copies end by
        # 4 n - 2 past it, short of the reader's bands.
        zeros = 1 if counted and i < n - 1 else 4 * (i + 1) - 1
        queue += [_INPUT, " " + "0 " * zeros]
        offset += 1 + zeros
    # The reader: c_K at place 0 and a 1 at r_K, two places an item.
    lanes, before = _lanes(n, counted=counted)
    starts = [
        2 * _PERIOD * b + _OFFSETS[lane] for lane, b in zip(lanes, before, strict=True)
    ]
    places = [1 + (o - 2 * k) % (2 * _V) for k, o in enumerate(starts)]
    items, stride = (max(places) + 1) // 2, 4 * (n + 1)
    for k, r in enumerate(places):
        cells[offset + stride * (r // 2) + 4 * k + 2] = 1
    # Pass 2 starts past every band, odd, where the entry comes to 6 mod 18.
    start = max(cells) + 1
    start += (4 * items - 5 - start) % _PERIOD
    last = offset + stride * (items - 1)
    queue.append(("2 " + "0 " * (stride - 5)) * (items - 1))
    queue.append("2 " + "0 " * (start - last - 5))
    # The first entry: the least place every K reaches, 2 mod 18, with the
    # period's parity that the same condition fixes.
    walk = [start + 6 * k + r for k, r in enumerate(places)]
    base = max(w - o for w, o in zip(walk, starts, strict=True))
    base += (2 + (start - 4 * items + 5) - base) % (2 * _PERIOD)
    for k, (w, o) in enumerate(zip(walk, starts, strict=True)):
        cells[offset + 4 * k] = (base + o - w) // 2
    rows = zip(_places(n, counted=counted), truth_table, strict=True)
    for place, answer in rows:
        cells[base + place] = _V + (answer == "1")
    length = -(-(max(cells) + 2) // _PERIOD) * _PERIOD
    program = [
        cells.get(x, _V if x % _PERIOD == _PERIOD - 2 else 0) for x in range(length)
    ]
    return layout_fragments([*queue, "| ", " ".join(map(str, program))])
