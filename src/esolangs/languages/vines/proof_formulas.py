"""Vines size, step and workspace formulas from the generator's layout."""

from functools import cache

from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _drawn, _grid, _pairs, _shifted, _starts
from esolangs.languages.vines.interpreter import _advance, _Image, _Vine


def _frame(n: int) -> tuple[int, int, int, int]:
    """Return the reader column, last input column, fold's first row and top row.

    The last hex digit has ``min(n, 4)`` bits and the widest, tallest path.
    """
    starts = _starts(n)
    clear = starts[-1][0] + len(starts[-1][1]) + 1 if starts else 3
    reader = clear + 2 * len(format((1 << n) // 2 + 1, "X"))
    last = reader + 2 * n + (n + 3) // 4 - 1
    fold = _shifted(n) + 1
    return reader, last, fold, fold + _folds(n) + _end(n, last) - reader + 3


def _folds(n: int) -> int:
    return (0, 0, 2, 4, 4)[min(n, 4)]


def _end(n: int, last: int) -> int:
    """Return the last digit vine's point after its fold."""
    return last - (0, 0, 1, 1, 3)[min(n, 4)]


def _tops(n: int) -> list[int]:
    """Return OR's writer columns' top rows.

    A column of ones spends ``@`` and one step a cell; OR's 0 drops column 1's
    first ``@``, so its others sit on even rows.  A ``|`` joins where an ``@``
    would meet the next pair's branch.
    """
    starts = _starts(n)
    span = (1 << n) // _pairs(n)
    up, down = (span + 1) // 2, span // 2
    guards = [branch + 1 for _, _, branch in starts] + [0]
    top = 2 * up - 2
    tops = [2 * down + 2, top + (0 < guards[0] <= top and guards[0] % 2 == 0)]
    for (_, _, branch), guard in zip(starts, guards[1:], strict=True):
        top = branch + 2 * up - 1
        met = branch < guard <= top and (guard - branch) % 2 == 1
        tops += [branch + 1 + 2 * down, top + met]
    return tops


def source_size(n: int, _program: str) -> int:
    """Characters of OR's own layout, the longest of any table's.

    Only the writer columns depend on a table whose every input is essential,
    and a 1 never shortens one.  One entry must be 0: from two pairs OR's sits
    in a column the taller ones to its right hide, and for one pair it costs
    the one character of a row column 0 still holds, where any 0 in column 0
    costs a row.  Rows by their right ends: the ground, three of ``>``, one of
    ``<``, the last digit's fold and diagonal, the reader's five, then the
    writers alone; one newline a line.
    """
    reader, last, _, row = _frame(n)
    size = (last + 1) + 3 * (last + 2) + (_shifted(n) - 3) * (last + 1)
    size += {
        1: 0,
        2: 2 * last,
        3: 4 * last + 1,
        4: 4 * last - 5,
    }[min(n, 4)]
    size += sum(range(reader + 2, _end(n, last) + 1)) + 5 * (reader + 1)
    tops = _tops(n)
    for column in reversed(range(len(tops))):
        size += max(tops[column] - row, 0) * (column + 1)
        row = max(row, tops[column])
    return size + row


def execution_terms(n: int, _program: str) -> dict[str, int]:
    """Return G generations of H lines, a step a line, for OR.

    The reader blooms two rows below its top: if the highest writer writes
    later, the second generation fixes that cell's answer and a third halts.
    """
    _, _, _, reads = _frame(n)
    climbs = max(_tops(n))
    return {"G": 2 + (climbs > reads - 2), "H": max(reads, climbs) + 1}


def workspace_terms(n: int, _program: str) -> dict[str, int]:
    """Return OR's peak parts on the all-ones row: H lines, K, V.

    K is the chunk indices' bits, V the vines': they peak on the ground or a
    row above it, before the digits and leaves stop.
    """
    chunks = -(-((1 << n) + 2) // 64)
    return {
        "H": execution_terms(n, "")["H"],
        "K": sum(max(i.bit_length(), 1) for i in range(chunks)),
        "V": _launch_bits(n),
    }


@cache
def _launch_bits(n: int) -> int:
    """Bits of OR's vines on the ground or after one row, every input 1."""
    # OR's own layout, not the complement the race ships from n = 5.
    image = _Image(
        _drawn(*_grid("0" + "1" * ((1 << n) - 1))).source.replace("$", PAIR[1])
    )
    above, _ = _advance(image.seeds, image.rows[-1], image.cells, {})
    return max(_vine_bits(image.seeds), _vine_bits(above))


def _vine_bits(vines: tuple[_Vine, ...]) -> int:
    """Each vine's point, value and pointer, and 8 bits of direction."""
    return sum(8 + sum(max(v.bit_length(), 1) for v in vine[:3]) for vine in vines)
