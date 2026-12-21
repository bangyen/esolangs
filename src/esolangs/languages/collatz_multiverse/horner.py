"""Collatz Multiverse cells built digit by digit and shifted a row at a time.

``t = B x + d`` appends a digit to an odd ``t`` in 19 characters where storing an
array cell takes 30, so a cell holds about ``2 sqrt(T)`` rows.

``t = 1 x - 1`` run twice drops a low 1 bit and the 0 above it, run once drops a
low 0.  A row is therefore the bits 01 or 10, three runs either way, and each
four rows end in a 1 that keeps ``t`` odd, two runs more: the runs that bring a
row to the bottom do not depend on the table.
"""

import re
from collections import Counter
from collections.abc import Iterator
from itertools import chain, count, product
from string import ascii_letters, digits

from esolangs.languages.collatz_multiverse._constants import _cm_chain, _cm_constants

#: Rows a digit holds, and the runs that drop one: three a row and two more.
_ROWS = 4
_RUNS = 3 * _ROWS + 2
_PAD = "z=z x+z,NOT PRINT."

#: Names the program spells itself; constants and input registers take the rest.
_TAKEN = frozenset("Aegimqstxz")


def cell_bits(n: int) -> int:
    """Inputs that pick a row within a cell; a digit line and a run balance."""
    return (n + 2) // 2


def _digit(rows: str) -> int:
    """The rows as 01 or 10, the first on top, over a closing 1."""
    value = 0
    for row in rows:
        value = 4 * value + 1 + int(row)
    return 2 * value + 1


def _repeated(table: str, rows: int) -> list[str]:
    """The blocks worth a constant, short to long, chosen from a cell down.

    A block of p bytes used u times takes at most p lines once and u more,
    against p a use, and each size's multiplier takes three.  A chosen block's
    halves then count once, so the constants hold O(T) bits.
    """
    chosen: list[str] = []
    counts = Counter(table[at : at + rows] for at in range(0, len(table), rows))
    size = rows
    while size >= 2 * _ROWS:
        # A byte is two digits; a longer block may already be bytes.
        lines = max(2, size // (2 * _ROWS))
        saved = {
            block: (uses - 1) * lines - uses
            for block, uses in counts.items()
            if (uses - 1) * lines > uses
        }
        if sum(saved.values()) <= 3:
            saved = {}
        chosen += sorted(saved, reverse=True)
        size //= 2
        halves = Counter[str]()
        for block, uses in counts.items():
            once = 1 if block in saved else uses
            halves[block[:size]] += once
            halves[block[size:]] += once
        counts = halves
    return chosen[::-1]


def horner_cells(table: str, total: int, inputs: list[int]) -> str:
    """Return the cell program with its shortest names."""
    return named("\n".join(horner_lines(table, total, inputs)), _TAKEN)


def horner_lines(table: str, total: int, inputs: list[int]) -> list[str]:
    """Build the cells, pick one by the high inputs and shift it by the low.

    ``table`` is read at ``inputs``, at least eight of the ``total``.
    """
    low = cell_bits(len(inputs))
    high = len(inputs) - low
    rows = 1 << low
    # Eight passes over one stretch of runs, the last for every lesser digit.
    stretch = low - 5
    runs = _RUNS << stretch
    lines: list[str] = []

    def line(target: str, factor: str, addend: str, flag: str = "NOT") -> None:
        lines.append(f"{target}={factor} x+{addend},{flag} PRINT.")

    # Control first falls through the runs with t, m and g at zero: t stays
    # zero and the jump after them adds zero to its own number.
    line("k1", "z", "lineNumber")
    line("k2", "z", "lineNumber")
    line("q", "z", "k1")
    line("k4", "z", "lineNumber")
    entry = len(lines)
    lines += ["t=k1 x+m,NOT PRINT."] * runs
    line("lineNumber", "q", "g")
    line("m", "z", "negativeOne")

    weights = [2 << i for i in reversed(range(high))]
    steps = [*(_RUNS << i for i in reversed(range(stretch))), 6, 3]
    # A jump lands on the next line.  The last pass skips three runs.
    last = entry + 3
    quads = {table[at : at + _ROWS] for at in range(0, len(table), _ROWS)}
    names = {block: f"k{_digit(block)}" for block in quads}
    needed = {*map(_digit, quads), 48, 49, 96, 512}
    needed |= {*weights, *steps, runs, entry, last}
    pending = set(_cm_chain(needed)) - {4}
    lines += _cm_constants(needed, pending=pending)

    bases = {_ROWS: "k512"}

    def append(target: str, block: str) -> None:
        """Push a named block's bits under the target's."""
        size = len(block)
        if size not in bases:
            half = size // 2
            while half not in bases:
                half //= 2
            while half < size:
                # (B - 1) B + B squares an even B through an odd register.
                base, half = bases[half], 2 * half
                bases[half] = f"b{half}"
                line(bases[half], "z", "m")
                line(bases[half], "k1", base)
                line(bases[half], base, base)
        line(target, bases[size], names[block])

    def pieces(block: str) -> Iterator[str]:
        if block in names:
            yield block
        else:
            half = len(block) // 2
            yield from pieces(block[:half])
            yield from pieces(block[half:])

    def build(target: str, block: str) -> None:
        first, *rest = pieces(block)
        line(target, "z", names[first])
        for piece in rest:
            append(target, piece)

    for block in _repeated(table, rows):
        name = f"u{len(names)}"
        build(name, block)
        names[block] = name

    line("i", "z", "k1")
    for at in range(0, len(table), rows):
        block = table[at : at + rows]
        if block not in names:
            build("t", block)
        line("A[i]", "z", names.get(block, "t"))
        line("i", "k1", "k2")

    lines += [f"w{i}=z x+input,NOT PRINT." for i in range(total)]
    reads = [f"w{i}" for i in inputs]
    line("s", "z", "k1")
    for read, weight in zip(reads, weights, strict=False):
        line(read, f"k{weight}", "z")
        line("s", "k1", read)
    line("t", "z", "A[s]")
    line("q", "z", "z")

    def shift(start: str) -> None:
        """Enter the runs at ``start + 1`` and come back to the next line."""
        if len(lines) % 2:
            lines.append(_PAD)
        line("g", "z", "lineNumber")
        line("g", "k1", "k2")
        line("lineNumber", "z", start)

    # A 1 keeps an earlier row, so it skips the runs a 0 takes.
    for at, read in enumerate(reads[high : high + 3]):
        line(read, f"k{runs}", f"k{entry}")
        for _ in range(4 >> at):
            shift(read)
    line("e", "z", f"k{last}")
    for read, step in zip(reads[high + 3 :], steps, strict=True):
        line(read, f"k{step}", "z")
        line("e", "k1", read)
    shift("e")
    # A 0 leaves t odd, then 96 and 48; a 1 leaves it even, then odd and 49.
    line("t", "z", "k96")
    line("t", "z", "k49", "DO")
    return lines


#: Constants, multipliers, repeated blocks and input registers.
RENAMED = r"\b[bkuw]\d+\b"


def named(program: str, taken: frozenset[str]) -> str:
    """Give the most used constants and registers the shortest names left."""
    counts = Counter(re.findall(RENAMED, program))
    letters = ascii_letters + "_"
    first = [name for name in letters if name not in taken]
    spare = chain(
        first,
        (
            "".join(name)
            for size in count(1)
            for name in product(first, *[letters + digits] * size)
        ),
    )
    names = dict(zip((name for name, _ in counts.most_common()), spare, strict=False))
    return re.sub(RENAMED, lambda match: names[match.group()], program)
