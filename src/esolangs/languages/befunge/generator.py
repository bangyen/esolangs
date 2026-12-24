"""Befunge Boolean program generator: the grid is the lookup table.

Reads integer bits in order. Two essential inputs form the divisor while
later inputs Horner-index a printable nibble; larger tables use six-bit cells.
The instruction pointer never enters the data.  A constant half of the first
input is raced as the live half plus one cell its rows are steered to; with
neither half constant, a constant quarter of the first two inputs is too.
A table symmetric in its essential inputs adds them instead: the count is
compared, masked for parity, or indexes the ``m + 1`` answers by count
(:func:`_symmetric`).  Inputs that interchange only within classes share a
weight, and the table is one answer a tuple of class counts; up to 80 answers
are one row, read at the weighted sum itself (two classes of six: 79 chars).
A table that few states answer (:mod:`esolangs.generation.machine`) walks
their cells, four commands an input (:func:`_walked`; n=12 two adjacent ones:
66 cells against 800).  Two numbers' halves are walked in step, the first
number's bits kept in the grid (:func:`_stepped`; a shared bit at n=12: 285 -> 112
chars).
Where the leading inputs leave only two tables, one row finds which and the
later inputs index it, and so on down a chain (:func:`_split`; three xored
quarters: 400 -> 294 cells).

Size:
    O(T) cells, O(n) executed commands, no branch or loop; n=4 parity: 11
    chars, n=10 random 1847: 335 chars, n=13 random 1847: 1,545 chars.
    Constants use 2n+3 cells/commands in one row, with
    2+bl(2n+2)+bl(2n-1) written bits. Narrow requests fold within 80x25.

Raises:
    GeneratorCapError: more than thirteen inputs, past the 80x25 grid.

Decisions:
    A grid has no subtrees, so nothing folds or is shared.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cached_property
from math import isqrt

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import (
    constant_output,
    packed_cells,
    symmetric_outputs,
)
from esolangs.generation.machine import machine, paired, state_cells
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    chained_lookups,
    input_weights,
    signed_sums,
    weighted_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.befunge.descriptor import check_arity as _check_cap
from esolangs.runtime._program import Program

_END = ".@"
#: A table cell is its answer's character.
_END_CELL = ",@"

#: Header cells beyond the input reads: narrow (single-digit columns), wide
#: (two-digit columns), packed (two-digit columns plus the six-bit decode).
_BOUND_NARROW = 18
_BOUND_WIDE = 30
_BOUND_PACKED = 64

#: Projected-count cap for the natural layout: a table whose projection
#: onto its essential inputs has at most this many entries is laid out
#: at its natural width instead of the grid's 80.  It saves area at
#: counts 1 and 2 and loses at counts 4 and 8, so the wide layout keeps
#: every larger table ([ablations.sqrt_width_layout]).
_NATURAL_LAYOUT_MAX_COUNT = 2


def _min_columns(count: int, bound: int) -> int:
    """Return the fewest columns that keep ``count`` and ``bound`` under 25 rows."""
    return (count + bound + 22) // 23 + 2


def _header_rows(bound: int, columns: int) -> int:
    """Return the rows a header of ``bound`` cells folds into at ``columns``."""
    return (bound + columns - 3) // (columns - 2)


def _header(reads: str, width: str, offset: str) -> str:
    """Return the lookup header: fold ``reads`` into an index, print ``g`` at it."""
    return "0" + reads + ":" + width + "%\\" + width + "/" + offset + "+g" + _END_CELL


def _natural_befunge(table: str, reads: str) -> str:
    """Put a straight header over the table's natural power-of-two rows."""
    table_width, width_literal = _natural_width(len(table))
    return "\n".join(_rows(_header(reads, width_literal, "1"), table, table_width))


def _natural_width(count: int) -> tuple[int, str]:
    """Return the power-of-two table width near ``sqrt(count)`` and its push."""
    shift = count.bit_length() // 2
    # ``1`` then ``2*`` shift times is ``2**shift``; both are single commands.
    return 1 << shift, "1" + "2*" * shift


def _rows(header: str, table: str, step: int) -> list[str]:
    """Return ``header`` over ``table`` cut into rows of ``step`` cells."""
    return [header, *(table[at : at + step] for at in range(0, len(table), step))]


def befunge(truth_table: str, width: int | None = None) -> str:
    """Return a Befunge grid; narrow requests use the layout's column floor."""
    n = _validate_truth_table(truth_table)
    _check_cap(n)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, bit, width)
    lookup = _Lookup(truth_table, n).render(width)
    if width is not None:
        return lookup
    folds = [_steered(*fold, n) for fold in _constant_halves(truth_table, n)]
    folds += [_quartered(*fold, n) for fold in _constant_quarters(truth_table, n)]
    counted = _symmetric(truth_table, n)
    grids = [
        lookup,
        *folds,
        *counted,
        *_walked(truth_table, n),
        *_stepped(truth_table, n),
    ]
    return min([*grids, *_split(truth_table, n)], key=_area)


def _split(truth_table: str, n: int) -> list[str]:
    """The grids that look the parts up in turn.

    Each table but the last holds the row, modulo 6 (9 past three tables),
    the next one's later inputs index
    (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    grids = []
    for splits in chained_lookups(
        input_weights(truth_table, n), lambda lookup: len(lookup.table)
    ):
        # ``2``..``5`` are 2..5 modulo 6, ``/``..``4`` 2..7 modulo 9.
        base, mod = (48, 6) if len(splits) < 3 else (45, 9)
        first = splits[0].first
        tables = [first.table, *(row for split in splits for row in split.blocks())]
        if len(splits) > 3 or max(map(len, tables)) > 80:
            continue
        lead = max(i for i, weight in enumerate(first.weights) if weight) + 1
        code = _summed_reads(first.weights[:lead]) + f"1g{mod}%"
        for at, split in enumerate(splits, 1):
            later = split.second.weights
            # The sum leaves what it reads before its first input on the stack.
            start = next(i for i, weight in enumerate(later) if weight)
            stop = (
                max(i for i, weight in enumerate(later) if weight) + 1
                if at < len(splits)
                else len(later)
            )
            code += "&$" * (start - lead)
            code += _summed_reads(later[start:stop]) + "\\g"
            code += f"{mod}%" if at < len(splits) else _END_CELL
            lead = stop
        # Table k's blocks are rows 2k and 2k + 1; the last keeps its answers.
        rows = [
            table.translate({48: base + row, 49: base + row + 1})
            if (row := 2 * ((index + 1) // 2) + 2) <= 2 * len(splits)
            else table
            for index, table in enumerate(tables)
        ]
        grids.append("\n".join([code, *rows]))
    return grids


def _symmetric(truth_table: str, n: int) -> list[str]:
    """The count-indexed grids of a table symmetric in its essential inputs.

    ``&&+&+`` leaves the count of ones (``&&*&*`` their AND).  A threshold
    compares it, parity masks it; any other profile is a row read by ``g``
    at the count (:func:`_summed_rows`), or an integer divided by the product
    of ``1 + bit`` on one row.  Majority at n=12: 853 -> 27 cells.
    """
    weights, table = input_weights(truth_table, n)
    m = sum(map(bool, weights))
    profile = symmetric_outputs(table, m) if m else None
    if profile is None:
        summed = signed_sums(WeightedLookup(weights, table)) if m > 1 else []
        return [grid for lookup in summed for grid in _weighed(lookup)]

    def fold(first: str, later: str) -> str:
        reads, seen = [], False
        for weight in weights:
            reads.append("&$" if not weight else later if seen else first)
            seen = seen or bool(weight)
        return "".join(reads)

    total = fold("&", "&+")
    low = profile[0]
    step = profile.rfind(low) + 1  # the least count answering the other way
    negate = "!" * (low == "1")
    if profile == low * step + profile[-1] * (m + 1 - step):
        if step == m:
            return [fold("&", "&*") + negate + _END]
        return [total + _literal(step - 1) + "`" + negate + _END]
    if profile == ((low + profile[1]) * m)[: m + 1]:
        return [total + "2%" + negate + _END]
    product = fold("&1+", "&1+*") + _literal(int(profile[::-1], 2)) + "\\/2%" + _END
    return [*_summed_rows(total, profile), product]


#: The least column that is a printable character, where the moves start.
_STEPPED = 33


def _walked(truth_table: str, n: int) -> list[str]:
    """The grids that walk a state machine's cells, an input at a time.

    A state is the column of its cells as a character, so ``&+0g`` turns it and
    a bit into the next, and ``2+0g`` into the answer.  The cells follow the
    code, or take a row of their own.
    """
    weights, table = input_weights(truth_table, n)
    if (found := machine(table)) is None:
        return []
    grids = []
    for row in (0, 1):
        reads = "".join(f"&+{row}g" if weight else "&$" for weight in weights)
        tail = f"2+{row}g{_END_CELL}"
        # The least column that is a character, and not the quote that ends one.
        first = 33 if row else max(35, len(reads) + len(tail) + 3)
        code = f'"{chr(first)}"{reads}{tail}'
        cells = state_cells(found, first)
        if first + len(cells) > 80:
            continue
        gap = "\n" + " " * first if row else " " * (first - len(code))
        grids.append(code + gap + cells)
    return grids


def _stepped(truth_table: str, n: int) -> list[str]:
    """The grid that walks two numbers' bits in step, if the inputs are even.

    The first number's bits go over code already run.  A state is the column of
    its two moves as a character, those of a set first bit a row lower, so the
    bit is the row ``g`` reads; its answer is in the third.
    """
    weights, table = input_weights(truth_table, n)
    kept = [i for i, weight in enumerate(weights) if weight]
    half = len(kept) // 2
    if half < 2 or len(kept) % 2 or (found := paired(table, 2 * half)) is None:
        return []
    code = f'"{chr(_STEPPED)}"'
    for i in range(n):
        if i not in kept:
            code += "&$"
        elif (at := kept.index(i)) < half:
            code += f"&{at}0p"
        else:
            code += f"&+{at - half}0gg"
    # The start is under the bits read so far, and each addition takes a bit.
    code += f"2g{_END_CELL}"
    if _STEPPED + 2 * len(found.answers) > 80:
        return []
    width = _STEPPED
    lines = [code[: width - 1] + "v"]
    back = code[width - 1 :][: width - 2]
    lines.append("v" + back[::-1].rjust(width - 2) + "<")
    lines.append(">" + code[2 * width - 3 :])
    cells = [
        "".join(
            " " if to is None else chr(width + 2 * to)
            for pair in zip(*found.moves[2 * row : 2 * row + 2], strict=True)
            for to in pair
        )
        for row in (0, 1)
    ]
    cells.append("".join(f"{int(bool(answer))} " for answer in found.answers))
    if len(lines[2]) > width:
        return []
    return [
        "\n".join(
            (line.ljust(width) + row).rstrip()
            for line, row in zip(lines, cells, strict=True)
        )
    ]


def _weighed(lookup: SignedSum) -> list[str]:
    """The grids reading ``lookup``'s answer at the inputs' weighted sum."""
    reads = _summed_reads(lookup.weights)
    table = lookup.outputs
    return _summed_rows(reads, table) or [_lookup_grid(table, reads)]


def _summed_reads(weights: Sequence[int]) -> str:
    """Leave the inputs' weighted sum over the least one."""
    low = sum(min(weight, 0) for weight in weights)
    # ``N`` negates; before an addition it makes that a subtraction.
    reads = weighted_sum(
        weights,
        lambda factor: (
            (_short(abs(factor)) + "*" if abs(factor) > 1 else "") + "N" * (factor < 0)
        ),
        read="&",
        skip="&$",
        lead="&",
    )
    reads = reads.replace("N+", "-").replace("N", "0\\-")
    if low:
        reads += _short(-low) + "+"
    return reads


def _summed_rows(reads: str, table: str) -> list[str]:
    """The grids whose ``table`` is one row of the torus: under ``reads``, or after."""
    if len(table) > 80:
        return []
    grids = [reads + "1g" + _END_CELL + "\n" + table]
    column = len(reads) + len("9+0g,@")
    while len(code := f"{reads}{_short(column)}+0g{_END_CELL}") > column:
        column += 1
    if column + len(table) <= 80:
        grids.append(code.ljust(column) + table)
    return grids


def _short(value: int) -> str:
    """Push ``value`` as a digit, a product of two, one plus a digit, or in decimal."""
    forms = [_literal(value)]
    for a in range(2, 10):
        q, r = divmod(value, a)
        if q <= 9:
            forms.append(f"{a}{q}*" + (f"{r}+" if r else ""))
    return min(forms, key=len)


def _constant_halves(truth_table: str, n: int) -> list[tuple[str, int, str]]:
    """The live half, side and digit for each constant half of the first input."""
    half = len(truth_table) // 2
    constant = constant_span_test(truth_table)
    return [
        (
            truth_table[(1 - side) * half : (2 - side) * half],
            side,
            truth_table[side * half],
        )
        for side in range(2 if n >= 2 else 0)
        if constant(side * half, (side + 1) * half)
    ]


def _steered(live: str, side: int, digit: str, n: int) -> str:
    """Index the live half and the digit at X, steering the constant side to X.

    The first input leaves m = [bit != side] under the live index r, and
    ``X-*X+`` makes it m(r - X) + X: the live side keeps r, the other reads X.
    """
    weights, table = input_weights(live, n - 1)
    target = _literal(len(table))
    reads = (
        ("&!" if side else "&")
        + "\\"
        + "".join("&\\2*+" if weight else "&$" for weight in weights)
        + f"{target}-*{target}+"
    )
    return _lookup_grid(table + digit, reads)


def _lookup_grid(table: str, reads: str) -> str:
    """Lay out a steered table: packed past 1,024 entries, else the smaller."""
    if len(table) > 1 << 10:
        return _packed_befunge(table, reads, None)
    plain = _plain_befunge(table, reads, None)
    packed = _packed_befunge(table, reads, None)
    return packed if _wins(packed, plain) else plain


def _constant_quarters(truth_table: str, n: int) -> list[tuple[str, int, str]]:
    """The other three quarters, index and digit of each constant quarter.

    Only where neither half is constant: a half fold is smaller.
    """
    quarter = len(truth_table) // 4
    constant = constant_span_test(truth_table)
    if n < 3 or constant(0, 2 * quarter) or constant(2 * quarter, 4 * quarter):
        return []
    return [
        (
            truth_table[: q * quarter] + truth_table[(q + 1) * quarter :],
            q,
            truth_table[q * quarter],
        )
        for q in range(4)
        if constant(q * quarter, (q + 1) * quarter)
    ]


def _quartered(live: str, q: int, digit: str, n: int) -> str:
    """Index three live quarters and the digit at X, steering quarter q to X.

    The first two inputs give j = 2b0 + b1, then m = [j != q] under the live
    quarter's index j - [j > q], which seeds the remaining reads.
    """
    target = _literal(len(live))
    reads = f"&2*&+::{q}`-\\{q}-!!\\" + "&\\2*+" * (n - 2) + f"{target}-*{target}+"
    return _lookup_grid(live + digit, reads)


class _Lookup:
    """Project and pack a table once for all requested widths."""

    def __init__(self, truth_table: str, n: int) -> None:
        self.original = truth_table
        self.n = n
        # An ignored input is read and popped; the table indexes the rest.
        self.weights, self.table = input_weights(truth_table, n)
        self.count = len(self.table)

    @cached_property
    def reads(self) -> str:
        return "".join("&\\2*+" if weight else "&$" for weight in self.weights)

    @cached_property
    def packed(self) -> str:
        return packed_cells(self.table, 6, offset=32)

    @cached_property
    def nibbles(self) -> tuple[str, int]:
        program = _one_row_nibbles(self.table, self.weights)
        return program, max(map(len, program.split("\n")))

    @cached_property
    def parity(self) -> int | None:
        return parity_bias(self.original)

    def render(self, width: int | None) -> str:
        """Choose a lookup or parity spelling at the requested width."""
        if width is None and self.count <= _NATURAL_LAYOUT_MAX_COUNT:
            return _natural_befunge(self.table, self.reads)
        # Literal y=1 addresses one 80-cell row, four bits per cell.
        if 4 <= self.count <= 4 * 80:
            nibble, needed = self.nibbles
            if width is None or width >= needed:
                return nibble
        if self.count > 1 << 10:
            return _packed_befunge(self.table, self.reads, width, data=self.packed)
        if width is not None and width < 4 and self.parity is not None:
            # At n=10 the vertical parity still fits within the 25-row torus.
            header = (
                "v&" + "&+" * (self.n - 1) + "2%" + ("!" if self.parity else "") + _END
            )
            return "\n".join(header)
        plain = _plain_befunge(self.table, self.reads, width)
        # The six-bit/plain race saved 40-50% by area at n=8/9 before
        # nibbles took the 8-input default ([ablations.six_bit_packing]).
        packed = _packed_befunge(self.table, self.reads, width, data=self.packed)
        return packed if _wins(packed, plain, width or 0) else plain


def _one_row_nibbles(table: str, weights: Sequence[int]) -> str:
    """Read two divisor bits, then index one printable-nibble data row."""
    parts: list[str] = []
    rank = 0
    for weight in weights:
        if not weight:
            parts.append("&$")
            continue
        if rank == 0:
            parts.append("&1+")
        elif rank == 1:
            parts.append("&3*1+*")
        else:
            parts.append("&" if rank == 2 else "2*&+")
        rank += 1
    if rank == 2:
        parts.append("0")
    header = "".join(parts) + "1g48*-\\/2%" + _END
    count = len(table) // 4
    # Exponent b0+2b1 reverses the high two table bits, not the later index.
    data = "".join(
        chr(
            32
            + int(table[i])
            + 2 * int(table[2 * count + i])
            + 4 * int(table[count + i])
            + 8 * int(table[3 * count + i])
        )
        for i in range(count)
    )
    return header + "\n" + data


def _constant(inputs: int, bit: str, width: int | None) -> str:
    """Read/discard every input, print the literal, and halt within 80x25."""
    header = "&$" * inputs + bit + _END
    if width is None or len(header) <= width:
        return header
    if width < 4 and len(header) < 25:
        return "\n".join("v" + header)
    columns = max(4, width)
    return "\n".join(_fold_header(lambda _rows: header, columns))


def _area(program: str) -> tuple[int, int]:
    """Return ``(area, widest row)`` of a grid."""
    rows = program.split("\n")
    widest = max(map(len, rows))
    return len(rows) * widest, widest


def _wins(candidate: str, incumbent: str, width: int = 0) -> bool:
    """Return whether ``candidate`` has less area and is no wider, or fits ``width``."""
    area, widest = _area(candidate)
    base_area, base_widest = _area(incumbent)
    return area < base_area and widest <= max(base_widest, width)


def _plain_befunge(table: str, reads: str, width: int | None) -> str:
    """Return the one-cell-per-entry grid, respecting its column floor."""
    count = len(table)
    if width is None:
        # The default build lays the table at the grid's width: at the
        # natural sqrt width the header sets the longest row while the
        # narrow table multiplies the row count, costing 2.5-4.1x the
        # wide layout's area at n=6..8 (retirement candidate 20).  An
        # explicit width still tries the natural layout first.
        table_width = 80
        build_width = _literal(80)
    else:
        # The natural grid: a straight header over a power-of-two table
        # width near ``sqrt(T)``; an over-wide header folds
        # (:func:`_fold_header`).
        table_width, build_width = _natural_width(count)
    rows = _rows(_header(reads, build_width, "1"), table, table_width)
    plain = "\n".join(rows)
    if width is None:
        width = 80
    if max(map(len, rows)) <= min(width, 80) and len(rows) <= 25:
        return plain
    # At most two decimal digits per coordinate on the 80x25 torus.
    # Reserving 23 rows of payload leaves the ceiling slack below 25 rows.
    # Single-digit column counts save twelve literal cells (10.5% of area at
    # n=6, widths 4-8; unreachable at n>=7); the narrow bound applies only
    # when it proves that the count remains single-digit.
    header_bound = len(reads) + _BOUND_NARROW
    columns = max(width, 4, _min_columns(count, header_bound))
    if columns >= 10:
        header_bound = len(reads) + _BOUND_WIDE
        columns = min(80, max(width, 4, _min_columns(count, header_bound)))
    literal = _literal(columns)
    header = _header(reads, literal, "1")
    if len(header) <= columns:
        # The header fits on one row: folding it over two rows adds a
        # full row of area and buys nothing at n=9/10, where 78 header
        # cells fit the 80 columns ([ablations.header_folding]).  Narrower
        # widths still fold below.
        return "\n".join(_rows(header, table, columns))
    folded = _fold_header(lambda rows: _header(reads, literal, rows), columns)
    folded.extend(table[base : base + columns] for base in range(0, count, columns))
    return "\n".join(folded)


def _fold_header(build: Callable[[str], str], columns: int) -> list[str]:
    """Return ``build(rows)`` as alternating instruction rows, ``rows`` of them.

    The header pushes its own row count to address the table below it.  A
    longer count only lengthens it, so the count climbs to a fixed point and
    no row is left blank.
    """
    step = columns - 2
    count = 1
    while (rows := -(-len(header := build(_literal(count))) // step)) != count:
        count = rows
    folded = []
    for row, base in enumerate(range(0, len(header), step)):
        payload = header[base : base + step].ljust(step)
        folded.append(
            ">" + payload + "v" if row % 2 == 0 else "v" + payload[::-1] + "<"
        )
    return folded


def _packed_befunge(
    truth_table: str, reads: str, width: int | None, *, data: str | None = None
) -> str:
    """Return a six-bit printable-ASCII lookup within the fixed torus."""
    count = (len(truth_table) + 5) // 6
    # Two-digit columns and a single-digit header offset cost 64 cells
    # beyond the input fold. Narrow layouts reserve the longer offset below;
    # the floor keeps header plus payload within the 25-row torus.
    bound = len(reads) + _BOUND_PACKED
    requested = 80 if width is None else width
    columns = min(80, max(requested, _min_columns(count, bound)))
    header_rows = _header_rows(bound, columns)
    if header_rows >= 10:
        # A two-digit offset needs six more cells; otherwise data starts
        # one row below the address encoded in g (n=8 parity, width=10).
        bound += len(_literal(header_rows)) - 1
        columns = min(80, max(requested, _min_columns(count, bound)))
    literal = _literal(columns)
    # For u = row % 6, its binary digits build 2**u without a loop:
    # (1+u%2)*(1+3*((u//2)%2))*(1+15*(u//4)).
    decode = (
        "0"
        + reads
        + ":6%:2%1+\\:2/2%3*1+\\4/35**1+**\\6/:"
        + literal
        + "%\\"
        + literal
        + "/"
    )
    # 48* is 32, the packed chr offset.
    folded = _fold_header(lambda rows: f"{decode}{rows}+g48*-\\/2%{_END}", columns)
    if data is None:
        data = packed_cells(truth_table, 6, offset=32)
    folded.extend(data[base : base + columns] for base in range(0, count, columns))
    return "\n".join(folded)


def _literal(value: int) -> str:
    """Push ``value`` with decimal Horner arithmetic, one digit per cell."""
    digits = str(value)
    return digits[0] + "".join("91+*" + digit + "+" for digit in digits[1:])


def balance_befunge(truth_table: str, default: str | None = None) -> str:
    """Return the best-balanced supported Befunge grid within its 80x25 torus.

    Each fixed header bound B gives H=ceil(B/(W-2))+ceil(T/W).  With
    A=CELL_ASPECT, its W=A*H crossing lies between s and s+2A for
    s=ceil(sqrt(A*(B+T))).
    """
    n = _validate_truth_table(truth_table)
    count = 1 << n
    _check_cap(n)
    if (bit := constant_output(truth_table)) is not None:
        if default is None:
            default = _constant(n, bit, None)
        length = 2 * n + 3
        # W = A*ceil(L/(W-2)); its crossing is 1+sqrt(1+A*L).
        side = 1 + isqrt(1 + CELL_ASPECT * length)
        candidates = [default, _constant(n, bit, 1)]
        candidates.extend(
            _constant(n, bit, max(4, width))
            for width in range(side - 1, side + CELL_ASPECT + 2)
        )
        return min(candidates, key=balance_score)
    lookup = _Lookup(truth_table, n)
    # The default is the least area; a larger counted grid can be squarer.
    default = befunge(truth_table) if default is None else default
    candidates = [default, *_symmetric(truth_table, n)]
    bound = 5 * n + _BOUND_WIDE
    if n > 10:
        count = (count + 5) // 6
        bound = 5 * n + _BOUND_PACKED
    floor = max(10, _min_columns(count, bound))
    # n <= 13 caps packed count+bound at 1495, hence floor <= 67 < 80.
    side = isqrt(CELL_ASPECT * (count + bound) - 1) + 1
    # H >= (B+T)/W and H <= (B+T)/(W-2)+2. Over 192 layouts (n=1..13),
    # offsets -1..2 from the crossing won every one (test oracle).
    candidates.extend(
        lookup.render(width)
        for width in dict.fromkeys(
            min(80, max(floor, width)) for width in (side - 1, side, side + 1, side + 2)
        )
    )
    best = min(candidates, key=balance_score)
    if "\n" in best:
        # Folded headers fit under the bound's floor (00011011: 12 to 10), and
        # the packed table's crossing is narrower (random n=9: 34 to 22); one
        # row stays, though ``&$&$&$&$&$&.@`` has the longer side.
        for width in range(8, min(80, balance_score(best)[0]) + 1):
            best = min(best, lookup.render(width), key=balance_score)
    return best


def befunge_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_befunge(request.table)
    return befunge(request.table, request.width)
