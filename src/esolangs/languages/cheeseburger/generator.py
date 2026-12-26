"""cheeseburger Boolean program generator: a stored table, indexed by adding.

Nothing jumps, so the program is straight-line.  A pointer D walks the table's
cells, each written by a copy, and the inputs then move a pointer S onto the
answer's cell.  A character read is 48 or 49, itself the address of cell W0 or
W1, so an input of weight w puts S in W0 and S + w in W1 and copies back the
one its character names (:func:`_index`): 21 characters and w increments.
For a weight of -w the cells swap, so a 0 adds w.

Three things shorten that.

- *Windows* (``b``, 2 or 3): a table cell holds a pointer into a de Bruijn
  string that has every ``2^b``-bit block as a window, so one cell answers
  ``2^b`` rows and the last b inputs index the window.  Cell k holds k for
  each window in use, so ``~k 4`` writes window k.  The same cells are the
  string's bits: once the table is written ``+k`` makes a 0, and the end tells
  k from k + 1 ([ablations.one_cell_a_bit_20261225]).
- *Chunks* (``high``): the first inputs index an array of pointers to chunks
  of the table, so the weights add up to about ``2 sqrt(T)`` and not T, and
  equal chunks are stored once.
- *Signs*: weights of either sign, the least whose sum decides the answer
  (``signed_sum``).  S starts at the least sum, where every negative weight's
  input is 1, so the offset costs nothing (n=12 a < b: 10,464 -> 1,853 chars,
  2026-12-26).

Size:
    O(T): 8 chars a row, or 9 a cell of 4 rows, or 10 a cell of 8 past about
    2,500 for its windows, and O(sqrt(T)) around them;
    n=4 parity: 343 chars, n=12 random 1847: 8,314 chars.
"""

from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Cells 0 and 1 are 48 and 49 while the table is written, cell 9 stays 0.
#: S indexes, X takes an input or walks the array of chunks, D walks the table.
_S, _X, _D, _ZERO = 2, 3, 4, 9
#: Cells holding the addresses of cell 1 and of S, X and D.
_TO_ONE, _TO_S, _TO_X, _TO_D = 5, 6, 7, 8
#: Where the written cells start: past the cells 48 and 49.
_FIRST = 50
#: Inputs that pick a bit of a window, in the small windows and the wide ones.
_BITS, _WIDE = 2, 3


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
    programs += [
        _lookup(entries, n, kept, weights, b, _named(k - b))
        for b in (_BITS, _WIDE)
        if k > b
    ]
    if (signed := signed_sum(entries, k)) is not None:
        programs.append(_lookup(signed.outputs, n, kept, signed.weights, 0, 0))
    return min(programs, key=len)


def _named(inputs: int) -> int:
    """Return how many of the inputs name a chunk."""
    return (inputs - 1) // 2


def _repeated(chunks: list[tuple[str, ...]]) -> set[tuple[str, ...]]:
    """Return the chunks to store once."""
    return {chunk for chunk, uses in Counter(chunks).items() if uses > 1}


def _windows(b: int, blocks: set[str]) -> tuple[list[str], dict[str, int], list[str]]:
    """Write the windows; return each block's cell and the lines that end the string.

    A bit of the string is a cell that holds its own address, which is what a copy
    through it leaves in the table.  Once the table is written a 0 gets one more.
    A 0 that starts no window in use stays an empty cell.
    """
    if not b:
        return [], {"0": _ZERO, "1": _TO_ONE}, []
    string = de_bruijn(1 << b)
    lines: list[str] = []
    zeros: list[str] = []
    source: dict[str, int] = {}
    for at, bit in enumerate(string, _FIRST):
        block = string[at - _FIRST : at - _FIRST + (1 << b)]
        if used := block in blocks:
            source[block] = at
        if used or bit == "1":
            lines.append(f"~{_TO_D} {_D}")
        if used and bit == "0":
            zeros.append(f"+{at}")
        lines.append(f"+{_D}")
    return lines, source, zeros


def _lookup(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...], b: int, high: int
) -> str:
    """Store ``entries`` as chunks of windows; index chunk, window and bit.

    ``high`` inputs name a chunk, the last ``b`` a bit of a window; 0 is one
    chunk and no windows.  Without either, ``weights`` index ``entries`` from
    the sum of the negative ones.
    """
    width = 1 << b
    blocks = [entries[at : at + width] for at in range(0, len(entries), width)]
    size = len(blocks) >> high
    chunks = [tuple(blocks[at : at + size]) for at in range(0, len(blocks), size)]
    lines = ["+0"] * 48 + [f"+{_TO_ONE}", f"~{_ZERO} {_TO_ONE}", "+1"]
    for cell, value in ((_TO_S, _S), (_TO_X, _X), (_TO_D, _D)):
        lines += [f"+{cell}"] * value
    lines += [f"~{_TO_ONE} {_TO_D}", f"+{_D}"]
    seen: dict[tuple[str, ...], int] = {}
    repeated = _repeated(chunks)
    windows, source, zeros = _windows(b, set(blocks))
    lines += windows
    first = _FIRST + windows.count(f"+{_D}")
    if array := bool(b or high):
        # The array's cells, then one for each repeated chunk's array cell.
        lines += [f"~{_TO_D} 1", f"~{_TO_D} {_TO_X}", *[f"+{_D}"] * len(chunks)]
        if repeated:
            lines += [f"~{_TO_D} {_TO_S}", *[f"+{_D}"] * len(repeated)]
    for chunk in chunks:
        if chunk in seen:
            lines += [f"~{seen[chunk]} {_X}", f"+{_X}"]
            continue
        if array:
            if chunk in repeated:
                seen[chunk] = first + len(chunks) + len(seen)
                lines += [f"~{_TO_X} {_S}", f"+{_S}"]
            lines += [f"~{_TO_D} {_X}", f"+{_X}"]
        for block in chunk:
            lines += [f"~{source[block]} {_D}", f"+{_D}"]
    lines.pop()  # nothing follows the last cell
    lines += zeros
    # Cell 49 has kept where the array starts.
    lines += [f"~1 {_TO_S}"] if array else [f"~{_TO_ONE} {_TO_S}", f"+{_S}"]
    follow = f"~{_S} {_TO_S}"
    window = len(kept) - b
    place = {i: at for at, i in enumerate(kept)}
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
    if not b:
        return "\n".join([*lines, f"~{_S} -1", "~-1 -1"])
    # X takes the bit's cell, its own address or the next one.  A 1 is written to
    # the first and a 0 to the second, and an empty cell names cell 0, a 0 too.
    lines += [f"~{_S} {_TO_X}", f"~{_TO_ONE} {_S}", f"+{_S}", f"~{_ZERO} {_S}"]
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
