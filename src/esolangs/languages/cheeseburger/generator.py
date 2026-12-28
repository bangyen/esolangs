"""cheeseburger Boolean program generator: a stored table, indexed by adding.

Nothing jumps, so the program is straight-line.  A pointer D walks the table's
cells, each written by a copy, and the inputs then move a pointer S onto the
answer's cell.  A character read is 48 or 49, itself the address of cell W0 or
W1, so an input of weight w puts S in W0 and S + w in W1 and copies back the
one its character names (:func:`_index`): 21 characters and w increments.
For a weight of -w the cells swap, so a 0 adds w.

D starts as low as cell 9 and steps over cells 48 and 49, the index's, copying
itself into cells 0 and 1 there, so the two characters cost no increments
([ablations.walk_past_48_20261226]).  A bit is a cell holding its own address
for a 1, empty for a 0, and the end tells them apart.  Three things shorten that.

- *Windows* (``b``, 2 or 3): a table cell holds a pointer into a de Bruijn
  string that has every ``2^b``-bit block as a window, so one cell answers
  ``2^b`` rows and the last b inputs index the window.  Cell k holds k for
  each window in use, so ``~k 4`` writes window k.  The same cells are the
  string's bits: once the table is written ``+k`` makes a 0, and the end tells
  k from k + 1 ([ablations.one_cell_a_bit_20261225]).
- *Overlap*: the string may instead be just the blocks in use, greedily
  overlapped (:func:`overlapped`); that also allows windows of 16 and 32
  answers, which no de Bruijn string this short holds.  Raced with the rest:
  0.860 over the 12 benchmark tables (n=12 brackets 2,992 -> 1,462), and
  random tables, which use nearly every window, keep the de Bruijn string.
- *Chunks* (``high``): the first inputs index an array of pointers to chunks
  of the table, so the weights add up to about ``2 sqrt(T)`` and not T, and
  equal chunks are stored once.
- *Signs*: weights of either sign, the least whose sum decides the answer
  (``signed_sum``).  S starts at the least sum, where every negative weight's
  input is 1, so the offset costs nothing (n=12 a < b: 10,464 -> 1,853 chars,
  2026-12-26).

Size:
    O(T): 8 chars a 1 and 3 a 0, or 9 a cell of 4 rows, or 10 a cell of 8
    past about 2,500 for its windows, and O(sqrt(T)) around them;
    n=4 parity: 328 chars, n=12 random 1847: 8,144 chars.
"""

from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: S indexes, X takes an input or walks the array of chunks, D walks the table.
#: Cell 9 stays 0 unless D starts there.
_S, _X, _D, _ZERO = 2, 3, 4, 9
#: Cells holding the addresses of cell 1 and of S, X and D.
_TO_ONE, _TO_S, _TO_X, _TO_D = 5, 6, 7, 8
#: The cells D steps over.
_GAP = 48
#: Inputs that pick a bit of a window, in the small windows and the wide ones.
_BITS, _WIDE = 2, 3
#: Windows also come from the blocks in use overlapped, not the de Bruijn string.
_OVERLAP = True
#: Inputs that pick a bit of windows only overlapped blocks hold: 16 and 32 answers.
_OVERLAPPED = (4, 5)


def cheeseburger(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Cell 1 is 0 for the reads, so they land in cell 0.
        lines = ["~-1 1"] * n + ["+1"] * (48 + int(bit))
        return "\n".join([*lines, "+2", "~2 -1", "~-1 -1"])
    kept = essential_inputs(truth_table, n)
    k = len(kept)
    entries = read_at(truth_table, kept, n)
    weights = tuple(1 << (k - 1 - i) for i in range(k))
    programs = [_lookup(entries, n, kept, weights, 0, 0)]
    # Chunks of bits too, as a 0 costs no copy: n=12 brackets is 2,992 chars
    # against 3,278 in windows (2026-12-26).
    programs += [
        _lookup(entries, n, kept, weights, b, _named(k - b))
        for b in (0, _BITS, _WIDE)
        if k > b
    ]
    if (signed := signed_sum(entries, k)) is not None:
        programs.append(_lookup(signed.outputs, n, kept, signed.weights, 0, 0))
    if _OVERLAP:
        # Brackets at n=12: 2,992 chars, 2,012 overlapped, 1,462 in windows of 32.
        programs += [
            _lookup(entries, n, kept, weights, b, _named(k - b), overlap=True)
            for b in (_BITS, _WIDE, *_OVERLAPPED)
            if k > b
        ]
    return min(programs, key=len)


def _named(inputs: int) -> int:
    """Return how many of the inputs name a chunk."""
    return (inputs - 1) // 2


def _repeated(chunks: list[tuple[str, ...]]) -> set[tuple[str, ...]]:
    """Return the chunks to store once."""
    return {chunk for chunk, uses in Counter(chunks).items() if uses > 1}


def _gap(string: int, runs: list[int]) -> int:
    """Return how many cells of the walk come before cell 48, at most 39.

    The walk is ``string`` cells, then ``runs`` of cells that must stay whole:
    the array, the cells of repeated chunks, each chunk.  The gap may cut the
    string anywhere, as its last windows are laid again past it.  Each cell
    before it is one increment fewer of D, which starts at 48 less this.
    """
    room = _GAP - _ZERO
    at = string
    if at >= room:
        return room
    for run in runs:
        if at + run > room:
            break
        at += run
    return at


def overlapped(blocks: set[str], width: int) -> str:
    """Return the blocks, all ``width`` long, greedily overlapped into one string.

    From the longest overlap down, each chain's last block takes the first
    unclaimed block whose start matches its end, unless that closes a loop;
    the chains are then joined.  A dictionary a length: O(width^2) a block.
    """
    order = sorted(blocks)
    after: list[tuple[int, int] | None] = [None] * len(order)
    claimed = [False] * len(order)
    head = list(range(len(order)))  # a chain's first block, at its last
    tail = list(range(len(order)))  # a chain's last block, at its first
    for overlap in range(width - 1, 0, -1):
        starts: dict[str, list[int]] = {}
        for at in reversed(range(len(order))):
            if not claimed[at]:
                starts.setdefault(order[at][:overlap], []).append(at)
        for at, block in enumerate(order):
            if after[at] is not None or not (free := starts.get(block[-overlap:])):
                continue
            own = []  # this chain's first block, which would close a loop
            while free and (claimed[free[-1]] or free[-1] == head[at]):
                if not claimed[nxt := free.pop()]:
                    own.append(nxt)
            if not free:
                free += own
                continue
            nxt = free.pop()
            free += own
            after[at], claimed[nxt] = (nxt, overlap), True
            first, last = head[at], tail[nxt]
            head[last], tail[first] = first, last
    string = ""
    for start in range(len(order)):
        if claimed[start]:
            continue
        at, string = start, string + order[start]
        while (link := after[at]) is not None:
            at, overlap = link
            string += order[at][overlap:]
    return string


def _windows(
    b: int, blocks: set[str], gap: int, string: str
) -> tuple[list[list[str]], dict[str, int], list[int]]:
    """Return the string's cells, each block's cell and the cells of 0s that start one.

    A bit of the string is a cell that holds its own address, which is what a copy
    through it leaves in the table.  Once the table is written a 0 gets one more.
    A 0 that starts no window in use stays an empty cell.  Cells are numbered in
    the walk; a gap inside the string lays its last ``2^b - 1`` bits again past it.
    """
    if not b:
        return [], {}, []
    width = 1 << b
    if gap < len(string):
        string = string[:gap] + string[gap - width + 1 :]
    cells: list[list[str]] = []
    source: dict[str, int] = {}
    zeros: list[int] = []
    for at, bit in enumerate(string):
        block = string[at : at + width]
        if used := block in blocks and not (at < gap < at + width):
            source[block] = at
        cells.append([f"~{_TO_D} {_D}"] if used or bit == "1" else [])
        if used and bit == "0":
            zeros.append(at)
    return cells, source, zeros


def _lookup(
    entries: str,
    n: int,
    kept: list[int],
    weights: tuple[int, ...],
    b: int,
    high: int,
    *,
    overlap: bool = False,
) -> str:
    """Store ``entries`` as chunks of windows; index chunk, window and bit.

    ``high`` inputs name a chunk, the last ``b`` a bit of a window; 0 is one
    chunk and no windows.  The windows are a de Bruijn string, or with
    ``overlap`` the blocks in use overlapped (:func:`overlapped`).  Without
    either, ``weights`` index ``entries`` from the sum of the negative ones.
    """
    width = 1 << b
    blocks = [entries[at : at + width] for at in range(0, len(entries), width)]
    size = len(blocks) >> high
    chunks = [tuple(blocks[at : at + size]) for at in range(0, len(blocks), size)]
    repeated = _repeated(chunks)
    array = bool(b or high)
    runs = [len(chunks), len(repeated)] if array else []
    string = (
        "" if not b else overlapped(set(blocks), width) if overlap else de_bruijn(width)
    )
    gap = _gap(len(string), runs + [size] * len(set(chunks)))
    walk, source, zeros = _windows(b, set(blocks), gap, string)
    cells = len(walk) + sum(runs) + size * len(set(chunks)) + 2
    # An empty cell: 9, or past the walk and the cell after it the end writes.
    zero = _ZERO if gap < _GAP - _ZERO else _ZERO + cells + 1

    def address(cell: int) -> int:
        return _GAP - gap + cell + 2 * (cell >= gap)

    # D copies itself into cell 0 through the empty cell at 48, into cell 1 at 49.
    at_gap = [[f"~{_TO_D} {zero}"], [f"~{_TO_D} {_TO_ONE}"]]
    if array:
        # S takes where the array starts, or with repeated chunks to walk cell 49
        # does: through cell 1, or through cell 0 before the gap, which moves it.
        arrays: list[list[str]] = [[] for _ in chunks]
        if not repeated:
            arrays[0] = [f"~{_TO_D} {_TO_S}", f"~{_TO_D} {_TO_X}"]
        elif gap <= len(walk):
            arrays[0] = [f"~{_TO_D} 1", f"~{_TO_D} {_TO_X}"]
        else:
            arrays[0] = [f"~{_TO_D} {zero}", f"~{_TO_D} {_TO_X}"]
            at_gap[0].insert(0, f"~{zero} {_TO_ONE}")
            at_gap[1].insert(0, f"~{_TO_ONE} {_D}")
        walk += arrays
    first_seen = len(walk)
    if repeated:
        walk += [[f"~{_TO_D} {_TO_S}"], *[[] for _ in range(len(repeated) - 1)]]
    seen: dict[tuple[str, ...], int] = {}
    pending: list[str] = []
    for chunk in chunks:
        if chunk in seen:
            pending += [f"~{address(seen[chunk])} {_X}", f"+{_X}"]
            continue
        head, pending = pending, []
        if not array:
            head.append(f"~{_TO_D} {_TO_S}")
        else:
            if chunk in repeated:
                seen[chunk] = first_seen + len(seen)
                head += [f"~{_TO_X} {_S}", f"+{_S}"]
            head += [f"~{_TO_D} {_X}", f"+{_X}"]
        for block in chunk:
            if b:
                cell = [f"~{address(source[block])} {_D}"]
            else:  # the block is a bit
                cell = [f"~{_TO_D} {_D}"] if block == "1" else []
            walk.append(head + cell)
            head = []
    walk[gap:gap] = at_gap
    lines = [f"+{_TO_ONE}"]
    for pointer, value in ((_TO_S, _S), (_TO_X, _X), (_TO_D, _D)):
        lines += [f"+{pointer}"] * value
    lines += [f"+{_D}"] * (_GAP - gap)
    for cell in walk:
        lines += [*cell, f"+{_D}"]
    lines.pop()  # nothing follows the last cell
    lines += pending
    lines += [f"+{address(at)}" for at in zeros]
    if repeated:
        lines.append(f"~1 {_TO_S}")  # cell 49 has kept where the array starts
    window = len(kept) - b
    place = {i: at for at, i in enumerate(kept)}
    follow = f"~{_S} {_TO_S}"
    for i in range(n):
        lines.append(f"~-1 {_TO_X}")
        if i not in place:
            continue
        at = place[i]
        if at == high and array:
            lines.append(follow)
        if at == window:
            lines.append(follow)
        end = high if at < high else window if at < window else len(kept)
        weight = 1 << (end - 1 - at)
        lines += _index(weight if array else weights[at])
    # X takes the bit's cell, its own address or the next one.  A 1 is written to
    # the first and a 0 to the second, and an empty cell names cell 0, a 0 too.
    lines += [f"~{_S} {_TO_X}", f"~{_TO_ONE} {_S}", f"+{_S}", f"~{zero} {_S}"]
    return "\n".join([*lines, f"~{_X} -1", "~-1 -1"])


def _index(weight: int) -> list[str]:
    """Add ``weight`` to S if the character in X is ``1``, or -weight if ``0``."""
    first, second = (0, 1) if weight > 0 else (1, 0)
    return [
        f"~{_TO_S} {first}",
        *[f"+{_S}"] * abs(weight),
        f"~{_TO_S} {second}",
        f"~{_X} {_TO_S}",
    ]


def cheeseburger_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return cheeseburger(request.table)
