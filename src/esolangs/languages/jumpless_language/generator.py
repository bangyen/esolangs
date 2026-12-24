"""Jumpless Language Boolean program generator: the table as cells, indexed.

No instruction branches, so the program is straight-line: it stores the
table in cells, folds the inputs into an index by doubling and adding, and
prints the cell the index names.  Input i is read into cell i as an absolute
48 or 49; toggled, it is relative and adds.  The first essential input's cell
is the index I (cell 0 below); every later one doubles I (``Set 0 |0``) and
adds itself.  One relative add then moves I from
``idx + 48(2^n - 1)`` onto the table.  Addresses are relative: the pointer
stays at 0.

Four tables race.  The instruction table (:func:`_copied`) stores the
table past ``Halt`` as instructions, ``Move 1`` for a minority entry and
an unwritten ``None`` for the rest, and ``Copy +1 |0 1`` runs entry I; it
wins at n=3..6.  The windowed table (:func:`_windowed`) spends one such
instruction on a block of 2, 4 or 8 entries: the cells hold a de Bruijn
string, ``Move m`` points at the block's window, and the last inputs
index into it; it wins from about n=7 (53% at n=12).  The cell tables
write the minority entries as ``Set k 1`` (``-1`` when the majority m is
1) and print 48 + m plus the entry, or write every entry as an absolute
48 or 49 and print ``Output |0``.

Inputs the table cannot tell apart add without doubling
(:func:`_reads`): each class sums into one cell, which then adds its place
value's worth into I, so the table is the answers by a count a class,
``k + 1`` of them when symmetric ([ablations.class_counts]).

A table that a machine of at most 15 states answers, reading the inputs in
order or their halves in step, from either end, also races a walk
(:mod:`.walk`): the pointer is the state, each input moves it, and ``Copy``
writes the repeated lines ([ablations.state_machine]).

Size:
    O(T): 4n lines for the reads, then a newline a majority entry and 7
    chars a minority one, or about 9 chars a block of 4 or 8 entries; a walk
    is about 30 chars a state and O(n) blank or O(log^2 n) copying ones;
    n=4 parity: 134 chars, n=12 random 1847: 7,755 chars (16,846 before).
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.jumpless_language.walk import walks
from esolangs.runtime._program import Program


def jumpless_language(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]``, the table stored in cells."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    lines = _reads(n, kept)
    if not kept:
        bit = truth_table[0]
        return "\n".join([*lines, f"Set 0 *{48 + int(bit)}", "Output 0", "Halt"])
    entries = read_at(truth_table, kept, n)
    programs = [_indexed(entries, n, kept)]
    programs += (
        _indexed(answers, n, kept, weights)
        for weights, answers in counted_lookups(
            WeightedLookup((1,) * len(kept), entries)
        )
    )
    programs += walks(entries, n, kept)
    return min(programs, key=len)


def _indexed(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> str:
    """Return the shortest of the three tables over ``entries``.

    With ``weights`` the index is their sum over the set inputs of ``kept``.
    """
    lines, index = _reads(n, kept, weights), _index(kept, weights)
    # Cells n and n+1 are free; the cell tables start at n+2.
    answer, total, base = n, n + 1, n + 2
    lines.append(f"Set {index} {base - 48 * _weight(len(kept), weights):+d}")
    full = [f"Set {base + j} *{48 + int(bit)}" for j, bit in enumerate(entries)]
    full += [*lines, f"Output |{index}", "Halt"]
    majority = int(entries.count("1") * 2 > len(entries))
    step = "-1" if majority else "1"
    sparse = [
        f"Set {base + j} {step}"
        for j, bit in enumerate(entries)
        if int(bit) != majority
    ]
    sparse += lines
    sparse += [
        f"Set {answer} ||{index}",
        f"Toggle {answer}",
        f"Set {total} *{48 + majority}",
        f"Set {total} |{answer}",
        f"Output {total}",
        "Halt",
    ]
    copied = _copied(entries, n, kept, weights)
    windowed = [
        _windowed(entries, n, kept, b)
        for b in (1, 2, 3)
        if not weights and b < len(kept)
    ]
    return min("\n".join(full), "\n".join(sparse), copied, *windowed, key=len)


def _index(kept: list[int], weights: tuple[int, ...] | None) -> int:
    """The cell the inputs fold into: the first one's of weight 1."""
    return kept[weights.index(1)] if weights else kept[0]


def _weight(k: int, weights: tuple[int, ...] | None) -> int:
    """How many 48s the folded index carries: one a unit of input weight."""
    return sum(weights) if weights else (1 << k) - 1


def _copied(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> str:
    """Store the table as instructions past ``Halt`` and copy the indexed one.

    An unwritten instruction is ``None`` and costs its newline; a minority
    entry is ``Move 1``.  ``Copy +1 |I 1`` copies entry I into the next
    line, and ``Output`` prints the majority or, one cell on, the minority.
    """
    lines, index = _reads(n, kept, weights), _index(kept, weights)
    majority = int(entries.count("1") * 2 > len(entries))
    lines += [f"Set {n} *{48 + majority}", f"Set {n + 1} *{49 - majority}"]
    # Copy reads I relative to itself, and the table starts 4 lines on.
    lines.append(f"Set {index} {4 - 48 * _weight(len(kept), weights):+d}")
    lines += [f"Copy +1 |{index} 1", "", f"Output {n}", "Halt"]
    table = ["Move 1" if int(bit) != majority else "" for bit in entries]
    while table and not table[-1]:
        table.pop()
    return "\n".join(lines + table)


def _windowed(entries: str, n: int, kept: list[int], b: int) -> str:
    """Store answers as a de Bruijn string in cells; a line a block of ``2^b``.

    Every ``2^b``-bit block is a window of the string, so table line H is
    ``Move m``, m the start of block H's window (none for m = 0).  The high
    inputs fold into H in the first's cell, the last ``b`` kept into L in cell A, and
    ``Output |*A`` prints the cell L past the moved pointer.  Ships from about
    n=7: the 2^b + 2^b - 1 cells' ``Set`` lines outweigh the lines saved below.
    """
    w = 1 << b
    # A majority-1 table takes the complement, so its common block is at 0.
    flip = entries.count("1") * 2 > len(entries)
    string = de_bruijn(w).translate(str.maketrans("01", "10") if flip else {})
    start = {string[m : m + w]: m for m in range(len(string) - w, -1, -1)}
    high, low = kept[:-b], kept[-b:]
    index, spare = low[0], _ignored(n, kept)
    lines = [f"Set {n + j} *{48 + int(bit)}" for j, bit in enumerate(string)]
    for i in range(n):
        lines += _fold(i, high if i in high else low) if i in kept else [spare]
    # Copy reads H relative to itself, and the table starts 4 lines on.
    lines.append(f"Set {high[0]} {4 - 48 * ((1 << len(high)) - 1):+d}")
    lines.append(f"Set {index} {n - 48 * (w - 1):+d}")
    lines += [f"Copy +1 |{high[0]} 1", "", f"Output |*{index}", "Halt"]
    table = [start[entries[h : h + w]] for h in range(0, len(entries), w)]
    while table and not table[-1]:
        table.pop()
    return "\n".join(lines + [f"Move {m}" if m else "" for m in table])


def _ignored(n: int, kept: list[int]) -> str:
    """Read an ignored input: all share the first one's cell, the shortest."""
    return f"Input {min({*range(n)} - {*kept}, default=0)}"


def _fold(i: int, group: list[int]) -> list[str]:
    """Read input i of ``group``, double the first one's cell and add it."""
    lines = [f"Input {i}", f"Toggle {i}"]
    if i != group[0]:
        lines += [f"Set {group[0]} |{group[0]}", f"Set {group[0]} |{i}"]
    return lines


def _reads(
    n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> list[str]:
    """Read every input; fold the k essential ones into cell I (``_index``).

    I ends relative ``idx + 48(2^k - 1)``.  With ``weights``, inputs of one
    weight sum into their first one's cell, the weight-1 class's being I, and
    each other sum then adds its weight into I by doubling itself: I ends the
    weighted count plus 48 a unit.
    """
    spare = _ignored(n, kept)
    lines: list[str] = []
    if weights is None:
        for i in range(n):
            lines += _fold(i, kept) if i in kept else [spare]
        return lines
    index = _index(kept, weights)
    sums: dict[int, int] = {}
    for i in range(n):
        if i not in kept:
            lines.append(spare)
            continue
        lines += [f"Input {i}", f"Toggle {i}"]
        total = sums.setdefault(weights[kept.index(i)], i)
        if total != i:
            lines.append(f"Set {total} |{i}")
    for weight, total in sums.items():
        # I is the weight-1 sum already; the rest add a binary place at a
        # time, doubling between.
        places = f"{weight:b}"[::-1] if total != index else ""
        for place, bit in enumerate(places):
            lines += [f"Set {total} |{total}"] * bool(place)
            lines += [f"Set {index} |{total}"] * int(bit)
    return lines


def jumpless_language_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return jumpless_language(request.table)
