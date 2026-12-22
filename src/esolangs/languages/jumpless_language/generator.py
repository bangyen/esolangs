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

Three tables race.  The instruction table (:func:`_copied`) stores the
table past ``Halt`` as instructions, ``Move 1`` for a minority entry and
an unwritten ``None`` for the rest, and ``Copy +1 |1 1`` runs entry I; it
wins from n=3.  The cell tables write the minority entries as ``Set k 1``
(``-1`` when the majority m is 1) and print 48 + m plus the entry, or write
every entry as an absolute 48 or 49 and print ``Output |1``.

Size:
    O(T): 5n lines for the reads, then a newline a majority entry and 7
    chars a minority one; n=4 parity: 279 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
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
    k = len(kept)
    # Cells n+1 and n+2 are free; the cell tables start at n+3.
    answer, total, base = n + 1, n + 2, n + 3
    lines.append(f"Set 1 {base - 48 * ((1 << k) - 1):+d}")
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
    return min("\n".join(full), "\n".join(sparse), _copied(entries, n, kept), key=len)


def _copied(entries: str, n: int, kept: list[int]) -> str:
    """Store the table as instructions past ``Halt`` and copy the indexed one.

    An unwritten instruction is ``None`` and costs its newline; a minority
    entry is ``Move 1``.  ``Copy +1 |1 1`` copies entry I into the next
    line, and ``Output`` prints the majority or, one cell on, the minority.
    """
    lines = _reads(n, kept)
    majority = int(entries.count("1") * 2 > len(entries))
    lines += [f"Set {n + 1} *{48 + majority}", f"Set {n + 2} *{49 - majority}"]
    # Copy reads I relative to itself, and the table starts 4 lines on.
    lines.append(f"Set 1 {4 - 48 * ((1 << len(kept)) - 1):+d}")
    lines += ["Copy +1 |1 1", "", f"Output {n + 1}", "Halt"]
    table = ["Move 1" if int(bit) != majority else "" for bit in entries]
    while table and not table[-1]:
        table.pop()
    return "\n".join(lines + table)


def _reads(n: int, kept: list[int]) -> list[str]:
    """Read every input; fold the k essential ones into cell 1.

    Cell 1 ends relative ``idx + 48(2^k - 1)``.
    """
    # Cell 0 takes each read, cell 1 is the index, 2..n the later inputs.
    lines: list[str] = []
    for i in range(n):
        lines.append("Input 0")
        if i not in kept:
            continue
        cell = 1 if i == kept[0] else i + 1
        lines += [f"Set {cell} |0", f"Toggle {cell}"]
        if cell != 1:
            lines += ["Set 1 |1", f"Set 1 |{cell}"]
    return lines


def jumpless_language_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return jumpless_language(request.table)
