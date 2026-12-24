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
Where the leading inputs leave only two tables, two cell tables are stored and
the first's entry stands for the second's first input (:func:`_split`).

From about four inputs the reads are written once and copied on
(:func:`_copying`, :mod:`.copies`): every input goes through cell 1 into the
index, so equal inputs have equal lines ([ablations.copied_reads]).

A table that a machine of at most 127 states answers, reading the inputs in
order or their halves in step, from either end, also races a walk
(:mod:`.walk`): the pointer is the state, each input moves it, and ``Copy``
writes the repeated lines ([ablations.state_machine]).

Size:
    O(T): 4n lines for the reads, then a newline a majority entry and 7
    chars a minority one, or about 9 chars a block of 4 or 8 entries; a walk
    is about 30 chars a state and O(n) blank or O(log^2 n) copying ones;
    n=4 parity: 134 chars, n=12 random 1847: 7,533 chars (16,846 before).
"""

from collections.abc import Callable
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.jumpless_language.copies import runs
from esolangs.languages.jumpless_language.walk import walks
from esolangs.runtime._program import Program


def jumpless_language(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]``, the table stored in cells."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        bit = truth_table[0]
        lines = ["Input 0"] * n + [f"Set 0 *{48 + int(bit)}", "Output 0", "Halt"]
        return "\n".join(lines)
    entries = read_at(truth_table, kept, n)
    programs = [_indexed(entries, n, kept)]
    programs += (
        _indexed(answers, n, kept, weights)
        for weights, answers in counted_lookups(
            WeightedLookup((1,) * len(kept), entries)
        )
    )
    programs += walks(entries, n, kept)
    summed = signed_sums(input_weights(truth_table, n, essential=kept))
    programs += (
        _two_parts(bit, m, rest, n) for m, bit, rest in split_tables(truth_table, n)
    )
    return min([*programs, *map(_summed, summed)], key=len)


def _two_parts(bit: str, m: int, rest: str, n: int) -> str:
    """Index ``bit``'s cells, then ``rest``'s with that entry as a character.

    Cell n is ``rest``'s first input, so it holds the fold; a cell table holds
    1 (-1 under a majority of ones) at each minority entry and nothing else.
    """
    first = essential_inputs(bit, m)
    second = essential_inputs(rest, n - m + 1)
    held = read_at(bit, first, m)
    last = read_at(rest, second, n - m + 1)
    # Stage two's later inputs keep their own cells.
    later = [m - 1 + i for i in second[1:]]
    spare = _ignored(n, [*first, *later])
    # Cell n is that fold, n+1 and n+2 build the answer, the tables follow.
    base, tables, majorities = n + 3, [], []
    for entries in (held, last):
        majority = int(entries.count("1") * 2 > len(entries))
        step = "-1" if majority else "1"
        tables += [
            f"Set {base + j} {step}"
            for j, value in enumerate(entries)
            if int(value) != majority
        ]
        majorities.append((base, majority))
        base += len(entries)
    (low, high), (top, other) = majorities
    lines = []
    for i in range(m):
        lines += _fold(i, first) if i in first else [spare]
    index = first[0]
    lines.append(f"Set {index} {low - 48 * (len(held) - 1):+d}")
    # A relative 48 or 49, as a read and toggled input is.
    lines += [f"Set {n} ||{index}", f"Toggle {n}", f"Set {n} {48 + high}"]
    for i in range(m, n):
        lines += _fold(i, [n, *later]) if i in later else [spare]
    lines.append(f"Set {n} {top - 48 * (len(last) - 1):+d}")
    lines += [f"Set {n + 1} ||{n}", f"Toggle {n + 1}", f"Set {n + 2} *{48 + other}"]
    lines += [f"Set {n + 2} |{n + 1}", f"Output {n + 2}", "Halt"]
    return "\n".join(tables + lines)


def _summed(lookup: SignedSum) -> str:
    """Return the shorter of two tables read at the signed sum of the inputs.

    ``Set 1 ||0`` adds cell 48 or 49, whichever the digit read into cell 0
    names: cell 48 holds 0 and cell 49 the input's weight, both relative.
    """
    weights, low, answers = lookup
    base = 50
    reads = ["Toggle 48", "Toggle 49", f"Set 1 {base - low}"]
    held = 0
    for weight in weights:
        reads.append("Input 0")
        if not weight:
            continue
        if weight != held:
            reads.append(f"Set 49 {weight - held}")
            held = weight
        reads.append("Set 1 ||0")
    full = [f"Set {base + j} *{48 + int(bit)}" for j, bit in enumerate(answers)]
    full += [*reads, "Output |1", "Halt"]
    majority = int(answers.count("1") * 2 > len(answers))
    sparse = [
        f"Set {base + j} {'-1' if majority else '1'}"
        for j, bit in enumerate(answers)
        if int(bit) != majority
    ]
    sparse += [*reads, "Set 2 ||1", "Toggle 2", f"Set 3 *{48 + majority}"]
    sparse += ["Set 3 |2", "Output 3", "Halt"]
    return min("\n".join(full), "\n".join(sparse), key=len)


class _Read(NamedTuple):
    """The lines that read the inputs, up to the ones after them.

    ``cells`` end relative, each the sum of its inputs' weights plus 48 a unit
    of weight, ``units`` in all; the cells from ``free`` on are unused.
    """

    cells: tuple[int, ...]
    units: tuple[int, ...]
    free: int
    then: Callable[[list[str]], list[str]]


def _indexed(
    entries: str, n: int, kept: list[int], weights: tuple[int, ...] | None = None
) -> str:
    """Return the shortest of the three tables over ``entries``.

    With ``weights`` the index is their sum over the set inputs of ``kept``.
    """
    k = len(kept)
    programs = []
    for read in (_stored(n, kept, weights), _copying(n, kept, [k], weights)):
        programs += [*_celled(entries, read), _copied(entries, read)]
    for b in (1, 2, 3):
        if not weights and b < k:
            programs += [_windowed(entries, r, b) for r in _halved(n, kept, b)]
    return min(programs, key=len)


def _halved(n: int, kept: list[int], b: int) -> list[_Read]:
    """The reads that fold all but the last ``b`` inputs apart from those."""
    return [_split(n, kept, b), _copying(n, kept, [len(kept) - b, b])]


def _celled(entries: str, read: _Read) -> list[str]:
    """Store every entry in a cell, or the minority ones, and print one."""
    (index,), (units,), answer = read.cells, read.units, read.free
    total, base = answer + 1, answer + 2
    place = f"Set {index} {base - 48 * units:+d}"
    full = [f"Set {base + j} *{48 + int(bit)}" for j, bit in enumerate(entries)]
    full += read.then([place, f"Output |{index}", "Halt"])
    majority = int(entries.count("1") * 2 > len(entries))
    step = "-1" if majority else "1"
    sparse = [
        f"Set {base + j} {step}"
        for j, bit in enumerate(entries)
        if int(bit) != majority
    ]
    sparse += read.then(
        [
            place,
            f"Set {answer} ||{index}",
            f"Toggle {answer}",
            f"Set {total} *{48 + majority}",
            f"Set {total} |{answer}",
            f"Output {total}",
            "Halt",
        ]
    )
    return ["\n".join(full), "\n".join(sparse)]


def _copied(entries: str, read: _Read) -> str:
    """Store the table as instructions past ``Halt`` and copy the indexed one.

    An unwritten instruction is ``None`` and costs its newline; a minority
    entry is ``Move 1``.  ``Copy +1 |I 1`` copies entry I into the next
    line, and ``Output`` prints the majority or, one cell on, the minority.
    """
    (index,), (units,), n = read.cells, read.units, read.free
    majority = int(entries.count("1") * 2 > len(entries))
    lines = [f"Set {n} *{48 + majority}", f"Set {n + 1} *{49 - majority}"]
    # Copy reads I relative to itself, and the table starts 4 lines on.
    lines.append(f"Set {index} {4 - 48 * units:+d}")
    lines += [f"Copy +1 |{index} 1", "", f"Output {n}", "Halt"]
    table = ["Move 1" if int(bit) != majority else "" for bit in entries]
    while table and not table[-1]:
        table.pop()
    return "\n".join(read.then(lines + table))


def _windowed(entries: str, read: _Read, b: int) -> str:
    """Store answers as a de Bruijn string in cells; a line a block of ``2^b``.

    Every ``2^b``-bit block is a window of the string, so table line H is
    ``Move m``, m the start of block H's window (none for m = 0).  The high
    inputs fold into H in one cell, the last ``b`` kept into L in cell A, and
    ``Output |*A`` prints the cell L past the moved pointer.  Ships from about
    n=7: the 2^b + 2^b - 1 cells' ``Set`` lines outweigh the lines saved below.
    """
    w = 1 << b
    # A majority-1 table takes the complement, so its common block is at 0.
    flip = entries.count("1") * 2 > len(entries)
    string = de_bruijn(w).translate(str.maketrans("01", "10") if flip else {})
    start = {string[m : m + w]: m for m in range(len(string) - w, -1, -1)}
    (high, low), (above, units), n = read.cells, read.units, read.free
    cells = [f"Set {n + j} *{48 + int(bit)}" for j, bit in enumerate(string)]
    # Copy reads H relative to itself, and the table starts 4 lines on.
    lines = [f"Set {high} {4 - 48 * above:+d}", f"Set {low} {n - 48 * units:+d}"]
    lines += [f"Copy +1 |{high} 1", "", f"Output |*{low}", "Halt"]
    table = [start[entries[h : h + w]] for h in range(0, len(entries), w)]
    while table and not table[-1]:
        table.pop()
    return "\n".join(
        cells + read.then(lines + [f"Move {m}" if m else "" for m in table])
    )


def _copying(
    n: int, kept: list[int], groups: list[int], weights: tuple[int, ...] | None = None
) -> _Read:
    """Read every input into one cell, so that equal inputs' lines are equal.

    The next ``groups`` of kept inputs each fold into a cell of their own,
    doubling it before every input, or adding its weight in binary places.
    """
    cells = [0, *range(2, len(groups) + 1)]
    ends = [cell for cell, size in zip(cells, groups, strict=True) for _ in range(size)]
    blocks: list[tuple[str, ...]] = []
    for i in range(n):
        if i not in kept:
            blocks.append(("Input 1",))
            continue
        rank = kept.index(i)
        cell = ends[rank]
        lines = [] if weights else [f"Set {cell} |{cell}"]
        lines += ["Input 1", "Toggle 1"]
        for place, bit in enumerate(f"{weights[rank] if weights else 1:b}"[::-1]):
            lines += ["Set 1 |1"] * bool(place) + [f"Set {cell} |1"] * int(bit)
        blocks.append(tuple(lines))
    units = [sum(weights)] if weights else [(1 << size) - 1 for size in groups]
    toggles = [f"Toggle {cell}" for cell in cells]
    return _Read(
        tuple(cells),
        tuple(units),
        len(groups) + 1,
        lambda rest: toggles + runs(blocks, rest),
    )


def _written(lines: list[str]) -> Callable[[list[str]], list[str]]:
    return lambda rest: lines + rest


def _ignored(n: int, kept: list[int]) -> str:
    """Read an ignored input: all share the first one's cell, the shortest."""
    return f"Input {min({*range(n)} - {*kept}, default=0)}"


def _fold(i: int, group: list[int]) -> list[str]:
    """Read input i of ``group``, double the first one's cell and add it."""
    lines = [f"Input {i}", f"Toggle {i}"]
    if i != group[0]:
        lines += [f"Set {group[0]} |{group[0]}", f"Set {group[0]} |{i}"]
    return lines


def _split(n: int, kept: list[int], b: int) -> _Read:
    """Read input i into cell i; fold the last ``b`` kept apart from the rest."""
    high, low = kept[:-b], kept[-b:]
    lines: list[str] = []
    for i in range(n):
        lines += (
            _fold(i, high if i in high else low) if i in kept else [_ignored(n, kept)]
        )
    units = (1 << len(high)) - 1, (1 << b) - 1
    return _Read((high[0], low[0]), units, n, _written(lines))


def _stored(n: int, kept: list[int], weights: tuple[int, ...] | None = None) -> _Read:
    """Read input i into cell i; fold the k essential ones into one of them.

    With ``weights``, inputs of one weight sum into their first one's cell, the
    weight-1 class's being the index, and each other sum then adds its weight
    into the index by doubling itself.
    """
    spare = _ignored(n, kept)
    lines: list[str] = []
    if weights is None:
        for i in range(n):
            lines += _fold(i, kept) if i in kept else [spare]
        return _Read((kept[0],), ((1 << len(kept)) - 1,), n, _written(lines))
    index = kept[weights.index(1)]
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
    return _Read((index,), (sum(weights),), n, _written(lines))


def jumpless_language_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return jumpless_language(request.table)
