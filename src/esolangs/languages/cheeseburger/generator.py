"""cheeseburger Boolean program generator: a stored table, indexed by adding.

Nothing jumps, so the program is straight-line.  A pointer D walks the table's
cells, each written by a copy, and the inputs then move a pointer S onto the
answer's cell.  A character read is 48 or 49, itself the address of cell W0 or
W1, so an input of weight w puts S in W0 and S + w in W1 and copies back the
one its character names (:func:`_index`): 21 characters and w increments.
For a weight of -w the cells swap, so a 0 adds w.

Three things shorten that.

- *Windows* (``b``): a table cell holds a pointer into a de Bruijn string
  that has every ``2^b``-bit block as a window, so one cell answers ``2^b``
  rows and the last b inputs index the window.  Cell k holds k for each
  window, so ``~k 4`` writes window k ([ablations.layouts]).
- *Chunks* (``high``): the first inputs index an array of pointers to chunks
  of the table, so the weights add up to about ``2 sqrt(T)`` and not T, and
  equal chunks are stored once.
- *Signs*: weights of either sign, the least whose sum decides the answer
  (``signed_sum``).  S starts at the least sum, where every negative weight's
  input is 1, so the offset costs nothing (n=12 a < b: 10,464 -> 1,853 chars).

Size:
    O(T): 8 chars a row, or 9 a cell of 4 rows, and O(sqrt(T)) around them;
    n=4 parity: 343 chars, n=12 random 1847: 10,464 chars.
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
#: Where the windows' cells start, and the table: past the cells 48 and 49.
_WINDOWS, _TABLE = 10, 50
#: Inputs that pick a bit of a window.
_BITS = 2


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
    if k > _BITS:
        programs.append(_lookup(entries, n, kept, weights, _BITS, _named(k - _BITS)))
    if (signed := signed_sum(entries, k)) is not None:
        programs.append(_lookup(signed.outputs, n, kept, signed.weights, 0, 0))
    return min(programs, key=len)


def _named(inputs: int) -> int:
    """Return how many of the inputs name a chunk."""
    return (inputs - 1) // 2


def _repeated(chunks: list[str]) -> set[str]:
    """Return the chunks to store once."""
    return {chunk for chunk, uses in Counter(chunks).items() if uses > 1}


def _prelude(b: int) -> tuple[list[str], dict[str, int]]:
    """Set the fixed cells and windows; return the cell each block copies."""
    lines = ["+0"] * 48 + [f"+{_TO_ONE}", f"~{_ZERO} {_TO_ONE}", "+1"]
    for cell, value in ((_TO_S, _S), (_TO_X, _X), (_TO_D, _D)):
        lines += [f"+{cell}"] * value
    # ``~source D`` writes the cell for a block of 2^b answers.
    source = {"0": _ZERO, "1": _TO_ONE}
    if not b:
        return lines, source
    width = 1 << b
    string = de_bruijn(width)
    lines += [f"+{_D}"] * _WINDOWS
    lines += [f"~{_TO_D} {_D}", f"+{_D}"] * (1 << width)
    for bit in string:
        lines += [f"~{source[bit]} {_D}", f"+{_D}"]
    lines.pop()  # nothing follows the last cell
    return lines, {string[m : m + width]: _WINDOWS + m for m in range(1 << width)}


def _lookup(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...], b: int, high: int
) -> str:
    """Store ``entries`` as chunks of windows; index chunk, window and bit.

    ``high`` inputs name a chunk, the last ``b`` a bit of a window; 0 is no
    array of chunks and no windows.  Without either, ``weights`` index
    ``entries`` from the sum of the negative ones.
    """
    lines, source = _prelude(b)
    width = 1 << b
    lines += [f"~{_TO_ONE} {_TO_D}", f"+{_D}"]
    size = len(entries) >> high
    chunks = [entries[at : at + size] for at in range(0, len(entries), size)]
    seen: dict[str, int] = {}
    if high:
        repeated = _repeated(chunks)
        # The array's cells, then one for each repeated chunk's array cell.
        lines += [f"~{_TO_D} {_TO_X}", *[f"+{_D}"] * len(chunks)]
        if repeated:
            lines += [f"~{_TO_D} {_TO_S}", *[f"+{_D}"] * len(repeated)]
    for chunk in chunks:
        if chunk in seen:
            lines += [f"~{seen[chunk]} {_X}", f"+{_X}"]
            continue
        if high:
            if chunk in repeated:
                seen[chunk] = _TABLE + len(chunks) + len(seen)
                lines += [f"~{_TO_X} {_S}", f"+{_S}"]
            lines += [f"~{_TO_D} {_X}", f"+{_X}"]
        for at in range(0, size, width):
            lines += [f"~{source[chunk[at : at + width]]} {_D}", f"+{_D}"]
    lines.pop()  # nothing follows the last cell
    lines += [f"~{_TO_ONE} {_TO_S}", f"+{_S}"]
    follow = f"~{_S} {_TO_S}"
    window = len(kept) - b
    place = {i: at for at, i in enumerate(kept)}
    for i in range(n):
        lines.append(f"~-1 {_TO_X}")
        if i not in place:
            continue
        at = place[i]
        if at == high and high:
            lines.append(follow)
        if at == window and b:
            # S is at window k's address k; the string is 2^width past it.
            lines += [follow, *[f"+{_S}"] * (1 << width)]
        end = high if at < high else window if at < window else len(kept)
        lines += _index(weights[at] if not b + high else 1 << (end - 1 - at))
    return "\n".join([*lines, f"~{_S} -1", "~-1 -1"])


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
