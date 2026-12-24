"""cheeseburger Boolean program generator: a stored table, indexed by adding.

Nothing jumps, so the program is straight-line.  A pointer D walks the table's
cells, each written by a copy, and the inputs then move a pointer S onto the
answer's cell.  A character read is 48 or 49, itself the address of cell W0 or
W1, so an input of weight w puts S in W0 and S + w in W1 and copies back the
one its character names (:func:`_index`): 21 characters and w increments.
For a weight of -w the cells swap, so a 0 adds w.

Four things shorten that.

- *Words* (``b`` of 1 or 2): a table cell holds a pointer into a de Bruijn
  string that has every ``2^b``-bit block as a window, so one cell answers
  ``2^b`` rows and the last b inputs index the window.  Cell k holds k for
  each window, so ``~k 4`` writes window k ([ablations.layouts]).
- *Chunks* (``high``): the first inputs index an array of pointers to chunks
  of the table, so the weights add up to about ``2 sqrt(T)`` and not T, and
  equal chunks are stored once.
- *Counts*: inputs the table cannot tell apart add equal weights
  (``counted_lookup``), over the answers by count.
- *Signs*: weights of either sign, the least whose sum decides the answer
  (``signed_sum``).  S starts at the least sum, where every negative weight's
  input is 1, so the offset costs nothing.

Where the leading inputs leave only two tables, two tables are stored and the
first's answer is copied into X where the second reads its first input, and
so on (:func:`_split`; ``f ^ g ^ h`` over thirds at n=12: 1,157 chars,
1,476 as two).  A table that few states answer
(:mod:`esolangs.generation.machine`) is walked by their moves, five lines an
input (:func:`_walk_states`; n=12 two adjacent ones: 911 chars against 3,020).

Size:
    O(T): 8 chars a row, or 9 a cell of 4 rows, and O(sqrt(T)) around them;
    n=4 parity: 343 chars, n=12 a < b: 1,853, n=12 random 1847: 10,464 chars.
"""

from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    read_at,
    signed_sum,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Cells 0 and 1 are 48 and 49 while the table is written, cell 9 stays 0.
#: S indexes, X takes an input or walks the array of chunks, D walks the table.
_S, _X, _D, _ZERO = 2, 3, 4, 9
#: Cells holding the addresses of cell 1 and of S, X and D.
_TO_ONE, _TO_S, _TO_X, _TO_D = 5, 6, 7, 8
#: Where the windows' cells start, and the table: past the cells 48 and 49.
_WINDOWS, _TABLE = 10, 50


def cheeseburger(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        # Cell 1 is 0 for the reads, so they land in cell 0.
        lines = ["~-1 1"] * n + ["+1"] * (48 + int(truth_table[0]))
        return "\n".join([*lines, "+2", "~2 -1", "~-1 -1"])
    k = len(kept)
    entries = read_at(truth_table, kept, n)
    weights = tuple(1 << (k - 1 - i) for i in range(k))
    programs = [
        _lookup(entries, n, kept, weights, b, high)
        for b in range(min(k, 3))
        for high in {0, max(0, (k - b - 1) // 2)}
    ]
    counted = counted_lookup(WeightedLookup((1,) * k, entries))
    if counted is not None:
        programs.append(_lookup(counted.table, n, kept, counted.weights, 0, 0))
    signed = signed_sum(entries, k)
    if signed is not None:
        programs.append(_lookup(signed.outputs, n, kept, signed.weights, 0, 0))
    for chain in split_chains(truth_table, n):
        programs += [_split(chain, b) for b in range(3)]
    if (found := machine(truth_table)) is not None:
        programs.append(_walk_states(found, n))
    return min(programs, key=len)


def _walk_states(found: Machine, n: int) -> str:
    """Store a state machine's moves and walk them: five lines an input.

    A state is the address of three cells, its moves on 0 and on 1 and its
    answer's character.  S names them, so copying through it fills cells 48
    and 49, and the character read copies one back.
    """
    states = len(found.answers)
    # The blocks stay clear of cells 48 and 49.
    base = _WINDOWS if _WINDOWS + 3 * states <= 48 else _TABLE
    lines, _ = _prelude(0)
    at = 0
    for state, answer in enumerate(found.answers):
        for bit, row in enumerate(found.moves):
            if (to := row[state]) is not None:
                lines += [f"+{base + 3 * state + bit}"] * (base + 3 * to)
        if answer is not None:
            cell = base + 3 * state + 2
            lines += [f"+{_D}"] * (cell - at)
            lines.append(f"~{_TO_ONE if answer else _ZERO} {_D}")
            at = cell
    lines += [f"+{_S}"] * base
    step = [f"~-1 {_TO_X}", f"~{_S} 0", f"+{_S}", f"~{_S} 1", f"~{_X} {_TO_S}"]
    lines += step * n
    return "\n".join([*lines, f"+{_S}", f"+{_S}", f"~{_S} -1", "~-1 -1"])


def _split(chain: tuple[str, ...], b: int) -> str:
    """Look each table up with the character before it as its first input.

    The first table starts at cell 50 and the others follow it, each cell a
    window of ``2^b`` answers, or one answer where a table has no more than
    ``b`` essential inputs.
    """
    width = 1 << b
    lines, source = _prelude(b)
    lines += [f"~{_TO_ONE} {_TO_D}", f"+{_D}"]
    sides = []
    for table in chain:
        size = len(table).bit_length() - 1
        kept = essential_inputs(table, size)
        if len(kept) <= b:
            return _split(chain, b - 1)
        entries = read_at(table, kept, size)
        for at in range(0, len(entries), width):
            lines += [f"~{source[entries[at : at + width]]} {_D}", f"+{_D}"]
        sides.append((size, kept, len(entries) // width))
    start = 1
    for at, (size, kept, cells) in enumerate(sides):
        # The answer is the character a second input would have been.
        lines += [f"~{_S} {_TO_X}"] if at else []
        lines += [f"~{_TO_ONE} {_TO_S}", *[f"+{_S}"] * start]
        lines += _walk(size, kept, b, read=int(at > 0))
        start += cells
    return "\n".join([*lines, f"~{_S} -1", "~-1 -1"])


def _walk(n: int, kept: list[int], b: int, *, read: int) -> list[str]:
    """Move S to the answer, reading inputs ``read`` on; X holds any before."""
    lines: list[str] = []
    window = len(kept) - b
    for i in range(n):
        if i >= read:
            lines.append(f"~-1 {_TO_X}")
        if i not in kept:
            continue
        at = kept.index(i)
        if at == window and b:
            lines += _window(b)
        end = window if at < window else len(kept)
        lines += _index(1 << (end - 1 - at))
    return lines


def _window(b: int) -> list[str]:
    """Follow S to its window k's address k; the string is 2^width past it."""
    return [f"~{_S} {_TO_S}", *[f"+{_S}"] * (1 << (1 << b))]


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
        repeated = {chunk for chunk, uses in Counter(chunks).items() if uses > 1}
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
            lines += _window(b)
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
