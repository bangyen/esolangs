"""Jumpless Language Boolean program generator: the table as cells, indexed.

No instruction branches, so the program is straight-line: it stores the
table in cells, folds the inputs into an index by doubling and adding, and
prints the cell the index names.  Each input is read into cell 0 and copied
onto a fresh cell, an absolute 0, so it is absolute 48 or 49 whether
``Input`` stores a relative or an absolute value; toggled, it is relative
and adds.  The first input's cell is the index I; every later one doubles I
(``Set 1 |1``) and adds itself.  One relative add then moves I from
``idx + 48(2^n - 1)`` onto the table.  Addresses are relative: the pointer
stays at 0.

Four tables race.  The instruction table (:func:`_copied`) stores the
table past ``Halt`` as instructions, ``Move 1`` for a minority entry and
an unwritten ``None`` for the rest, and ``Copy +1 |1 1`` runs entry I; it
wins at n=3..6.  The windowed table (:func:`_windowed`) spends one such
instruction on a block of 2, 4 or 8 entries: the cells hold a de Bruijn
string, ``Move m`` points at the block's window, and the last inputs
index into it; it wins from about n=7 (53% at n=12).  The cell tables
write the minority entries as ``Set k 1`` (``-1`` when the majority m is
1) and print 48 + m plus the entry, or write every entry as an absolute
48 or 49 and print ``Output |1``.

Inputs the table cannot tell apart add without doubling
(:func:`_reads`): each class sums into one cell, which then adds its place
value's worth into I, so the table is the answers by a count a class,
``k + 1`` of them when symmetric ([ablations.class_counts]).

Size:
    O(T): 5n lines for the reads, then a newline a majority entry and 7
    chars a minority one, or about 9 chars a block of 4 or 8 entries;
    n=4 parity: 205 chars, n=12 random 1847: 7,866 chars (16,846 before).
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def jumpless_language(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]``, the table stored in cells."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    lines = _reads(n, kept)
    if not kept:
        bit = truth_table[0]
        return "\n".join([*lines, f"Set 1 *{48 + int(bit)}", "Output 1", "Halt"])
    entries = read_at(truth_table, kept, n)
    programs = [_indexed(entries, n, kept)]
    counted = counted_lookup(WeightedLookup((1,) * len(kept), entries))
    if counted is not None:
        programs.append(_indexed(counted.table, n, kept, counted.weights))
    return min(programs, key=len)


def _indexed(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> str:
    """Return the shortest of the three tables over ``entries``.

    With ``weights`` the index is their sum over the set inputs of ``kept``.
    """
    lines = _reads(n, kept, weights)
    # Cells n+1 and n+2 are free; the cell tables start at n+3.
    answer, total, base = n + 1, n + 2, n + 3
    lines.append(f"Set 1 {base - 48 * _weight(len(kept), weights):+d}")
    full = [f"Set {base + j} *{48 + int(bit)}" for j, bit in enumerate(entries)]
    full += [*lines, "Output |1", "Halt"]
    majority = int(entries.count("1") * 2 > len(entries))
    step = "-1" if majority else "1"
    sparse = [
        f"Set {base + j} {step}"
        for j, bit in enumerate(entries)
        if int(bit) != majority
    ]
    sparse += lines
    sparse += [
        f"Set {answer} ||1",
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


def _weight(k: int, weights: tuple[int, ...] | None) -> int:
    """How many 48s the folded index carries: one a unit of input weight."""
    return sum(weights) if weights else (1 << k) - 1


def _copied(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> str:
    """Store the table as instructions past ``Halt`` and copy the indexed one.

    An unwritten instruction is ``None`` and costs its newline; a minority
    entry is ``Move 1``.  ``Copy +1 |1 1`` copies entry I into the next
    line, and ``Output`` prints the majority or, one cell on, the minority.
    """
    lines = _reads(n, kept, weights)
    majority = int(entries.count("1") * 2 > len(entries))
    lines += [f"Set {n + 1} *{48 + majority}", f"Set {n + 2} *{49 - majority}"]
    # Copy reads I relative to itself, and the table starts 4 lines on.
    lines.append(f"Set 1 {4 - 48 * _weight(len(kept), weights):+d}")
    lines += ["Copy +1 |1 1", "", f"Output {n + 1}", "Halt"]
    table = ["Move 1" if int(bit) != majority else "" for bit in entries]
    while table and not table[-1]:
        table.pop()
    return "\n".join(lines + table)


def _windowed(entries: str, n: int, kept: list[int], b: int) -> str:
    """Store answers as a de Bruijn string in cells; a line a block of ``2^b``.

    Every ``2^b``-bit block is a window of the string, so table line H is
    ``Move m``, m the start of block H's window (none for m = 0).  The high
    inputs fold into H in cell 1, the last ``b`` kept into L in cell A, and
    ``Output |*A`` prints the cell L past the moved pointer.  Ships from about
    n=7: the 2^b + 2^b - 1 cells' ``Set`` lines outweigh the lines saved below.
    """
    w = 1 << b
    # A majority-1 table takes the complement, so its common block is at 0.
    flip = entries.count("1") * 2 > len(entries)
    string = de_bruijn(w).translate(str.maketrans("01", "10") if flip else {})
    start = {string[m : m + w]: m for m in range(len(string) - w, -1, -1)}
    high, low = kept[:-b], kept[-b:]
    index, cells = n + 1, n + 2
    lines = [f"Set {cells + j} *{48 + int(bit)}" for j, bit in enumerate(string)]
    for i in range(n):
        lines.append("Input 0")
        for group, into in ((high, 1), (low, index)):
            if i in group:
                cell = into if i == group[0] else i + 1
                lines += [f"Set {cell} |0", f"Toggle {cell}"]
                if cell != into:
                    lines += [f"Set {into} |{into}", f"Set {into} |{cell}"]
    # Copy reads H relative to itself, and the table starts 4 lines on.
    lines.append(f"Set 1 {4 - 48 * ((1 << len(high)) - 1):+d}")
    lines.append(f"Set {index} {cells - 48 * (w - 1):+d}")
    lines += ["Copy +1 |1 1", "", f"Output |*{index}", "Halt"]
    table = [start[entries[h : h + w]] for h in range(0, len(entries), w)]
    while table and not table[-1]:
        table.pop()
    return "\n".join(lines + [f"Move {m}" if m else "" for m in table])


def _reads(
    n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> list[str]:
    """Read every input; fold the k essential ones into cell 1.

    Cell 1 ends relative ``idx + 48(2^k - 1)``.  With ``weights``, inputs
    of one weight sum into their first one's cell, the weight-1 class's
    being cell 1, and each other sum then adds its weight into cell 1 by
    doubling itself: cell 1 ends the weighted count plus 48 a unit.
    """
    # Cell 0 takes each read, cell 1 is the index, 2..n the later inputs.
    lines: list[str] = []
    if weights is None:
        for i in range(n):
            lines.append("Input 0")
            if i not in kept:
                continue
            cell = 1 if i == kept[0] else i + 1
            lines += [f"Set {cell} |0", f"Toggle {cell}"]
            if cell != 1:
                lines += ["Set 1 |1", f"Set 1 |{cell}"]
        return lines
    index = kept[weights.index(1)]
    # The index's own input holds cell 1; input 0 takes its cell instead.
    cells = {i: 1 if i == index else i + 1 if i else index + 1 for i in kept}
    sums: dict[int, int] = {}
    for i in range(n):
        lines.append("Input 0")
        if i not in kept:
            continue
        lines += [f"Set {cells[i]} |0", f"Toggle {cells[i]}"]
        total = sums.setdefault(weights[kept.index(i)], cells[i])
        if total != cells[i]:
            lines.append(f"Set {total} |{cells[i]}")
    for weight, total in sums.items():
        # Cell 1 is the weight-1 sum already; the rest add a binary place
        # at a time, doubling between.
        places = f"{weight:b}"[::-1] if total != 1 else ""
        for place, bit in enumerate(places):
            lines += [f"Set {total} |{total}"] * bool(place)
            lines += [f"Set 1 |{total}"] * int(bit)
    return lines


def jumpless_language_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return jumpless_language(request.table)
