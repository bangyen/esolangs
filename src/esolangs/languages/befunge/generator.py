"""Befunge Boolean program generator: the grid is the lookup table.

The inputs add up to a cell's place, and ``g`` reads it.  Up to 80 answers are
the row below the code; more are cut into rows and found by a division, or
packed seven to a character (:func:`_packed_befunge`), at the width with the
least area (random at n=12: 690 cells).  Where few weighted sums of the inputs
decide the table, the answers are one a sum (majority at n=12: 54 cells,
2026-12-26), and a table that few states answer walks their cells, four commands an
input (:func:`_walked`; two adjacent ones at n=12: 114).

Size:
    O(T) cells, O(n) executed commands, no branch or loop; n=4 parity: 22
    chars, n=10 random 1847: 236 chars, n=13 random 1847: 1,317 chars.
    Constants use 2n+3 cells/commands in one row, with
    2+bl(2n+2)+bl(2n-1) written bits. Narrow requests fold within 80x25.

Raises:
    GeneratorCapError: more than thirteen inputs, past the 80x25 grid.

Decisions:
    A grid has no subtrees, so nothing folds or is shared.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine, state_cells
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    readings,
    signed_sum,
    weighted_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.befunge.descriptor import check_arity as _check_cap
from esolangs.runtime._program import Program

_END = ".@"
#: The fewest columns a folded header has: its turns and two commands.
_LEAST = 4
#: A table cell is its answer's character.
_END_CELL = ",@"

#: Header cells beyond the input reads: narrow (single-digit columns), wide
#: (two-digit columns), packed (two-digit columns plus the seven-bit decode).
_BOUND_NARROW = 18
_BOUND_WIDE = 30
_BOUND_PACKED = 41

#: The bits of a packed cell that hold answers.  Without bit 5 each byte has a
#: partner, and one of the two is no control character or line break.
_BITS = (0, 1, 2, 3, 4, 6, 7)
_WORD = len(_BITS)
#: The cells before the packed ones: what divides a cell for each answer it holds,
#: printable at 40 over.
_DIVISORS = "".join(chr(40 + (1 << bit)) for bit in _BITS)


def _min_columns(count: int, bound: int) -> int:
    """Return the fewest columns that keep ``count`` and ``bound`` under 25 rows."""
    return (count + bound + 22) // 23 + 2


def _header_rows(bound: int, columns: int) -> int:
    """Return the rows a header of ``bound`` cells folds into at ``columns``."""
    return (bound + columns - 3) // (columns - 2)


def _header(reads: str, width: str, offset: str) -> str:
    """Return the lookup header: ``g`` at the row and column ``reads`` counts to."""
    return f"{reads}:{width}%\\{width}/{offset}+g{_END_CELL}"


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
    projected = _projected(truth_table, n)
    if width is not None:
        # A grid no wider than asked for comes before a smaller one that is.
        return min(
            (
                _lookup(table, _row_number(weights), width)
                for weights, table in projected
            ),
            key=lambda grid: (max(width, _area(grid)[1]), _area(grid)),
        )
    grids: list[str | None] = []
    for weights, table in projected:
        reads = _row_number(weights)
        # Fewer columns may leave less of the last rows empty.
        grids += _lookup(table, reads, None), *_narrowed(table, reads)
        grids += _summed(weights, table), _walked(weights, table)
    return min(filter(None, grids), key=_area)


def _projected(truth_table: str, n: int) -> list[WeightedLookup]:
    """Return each input's weight in the row number, 0 for one left out."""
    return [
        input_weights(truth_table, n, essential=used)
        for used in readings(truth_table, n)
    ]


def _lookup(table: str, reads: str, width: int | None) -> str:
    """Return the grid that prints ``table``'s cell at the count ``reads`` leaves."""
    code = f"{reads}1g{_END_CELL}"
    if max(len(code), len(table)) <= min(width or 80, 80):
        return f"{code}\n{table}"
    if len(table) > 1 << 10:
        return _packed_befunge(table, reads, width)
    plain = _plain_befunge(table, reads, width)
    packed = _packed_befunge(table, reads, width)
    return packed if _wins(packed, plain, width or 0) else plain


def _narrowed(table: str, reads: str) -> list[str]:
    """Return the lookup at every width under the grid's own, or none on one row."""
    if len(table) <= 80:
        return []
    return [_lookup(table, reads, width) for width in range(_LEAST, 80)]


def _summed(weights: Sequence[int], table: str) -> str | None:
    """Return the lookup of ``table`` by a weighted sum of its inputs, if one serves."""
    kept = [i for i, weight in enumerate(weights) if weight]
    if (signed := signed_sum(table, len(kept))) is None:
        return None
    by_input = dict(zip(kept, signed.weights, strict=True))
    reads = _reads([by_input.get(i, 0) for i in range(len(weights))])
    return _lookup(signed.outputs, reads, None)


def _walked(weights: Sequence[int], table: str) -> str | None:
    """Return the grid that walks a state machine's cells, an input at a time.

    A state is the column of its cells as a character, so ``&+1g`` turns it and
    a bit into the next, and ``2+1g`` into the answer.  The first is the least
    column that is a character, past ``!``.
    """
    if (found := machine(table)) is None:
        return None
    first = 33
    cells = " " * first + state_cells(found, first)
    if len(cells) > 80:
        return None
    reads = "".join("&+1g" if weight else "&$" for weight in weights)
    return f'"{chr(first)}"{reads}2+1g{_END_CELL}\n{cells}'


def _row_number(weights: Sequence[int]) -> str:
    """Leave the row number over the inputs that count."""
    first = next((i for i, weight in enumerate(weights) if weight), len(weights))
    later = "".join("2*&+" if weight else "&$" for weight in weights[first + 1 :])
    return "&$" * first + "&" + later


def _reads(weights: Sequence[int]) -> str:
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


def _short(value: int) -> str:
    """Push ``value`` as a digit, a product of two, one plus a digit, or in decimal."""
    forms = [_literal(value)]
    for a in range(2, 10):
        q, r = divmod(value, a)
        if q <= 9:
            forms.append(f"{a}{q}*" + (f"{r}+" if r else ""))
    return min(forms, key=len)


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


def _packed_befunge(truth_table: str, reads: str, width: int | None) -> str:
    """Return a lookup of seven answers a cell within the fixed torus.

    Row ``r``'s cell is ``r // 7`` past the divisors, which are the first cells
    below the header; the one at ``r % 7`` brings the answer to the cell's low bit.
    """
    count = _packed_count(len(truth_table))
    # Two-digit columns and a single-digit header offset cost 41 cells
    # beyond the input fold. Narrow layouts reserve the longer offset below;
    # the floor keeps header plus payload within the 25-row torus.
    bound = len(reads) + _BOUND_PACKED
    # The divisors share a row.
    requested = 80 if width is None else max(width, _WORD)
    columns = min(80, max(requested, _min_columns(count, bound)))
    header_rows = _header_rows(bound, columns)
    if header_rows >= 10:
        # A two-digit offset needs six more cells, twice; otherwise data starts
        # one row below the address encoded in g (n=8 parity, width=10).
        bound += 2 * (len(_literal(header_rows)) - 1)
        columns = min(80, max(requested, _min_columns(count, bound)))
    literal = _literal(columns)
    # 58* is 40, the divisors' offset.
    folded = _fold_header(
        lambda rows: (
            f"{reads}:{_WORD}%{rows}g58*-\\{_WORD}/{_WORD}+"
            f":{literal}%\\{literal}/{rows}+g\\/2%{_END}"
        ),
        columns,
    )
    data = _DIVISORS + _packed_cells(truth_table)
    folded.extend(data[base : base + columns] for base in range(0, count, columns))
    return "\n".join(folded)


def _packed_count(answers: int) -> int:
    """Return the cells ``answers`` take packed, the divisors among them."""
    return _WORD - (-answers // _WORD)


def _packed_cells(table: str) -> str:
    """Return a cell for every seven answers, the first in the low bit."""
    cells = []
    for start in range(0, len(table), _WORD):
        word = table[start : start + _WORD]
        cell = sum(1 << bit for bit, at in zip(_BITS, word, strict=False) if at == "1")
        # Bit 5 is not read: it lifts 0 to 31 and 128 to 159 off the controls.
        cells.append(chr(cell if cell & 64 else cell | 32))
    return "".join(cells)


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
    lookups = [
        (table, _row_number(weights)) for weights, table in _projected(truth_table, n)
    ]
    candidates = [befunge(truth_table) if default is None else default]
    bound = 5 * n + _BOUND_WIDE
    if n > 10:
        count = _packed_count(count)
        bound = 5 * n + _BOUND_PACKED
    floor = max(10, _min_columns(count, bound))
    # n <= 13 caps packed count+bound at 1284, hence floor <= 58 < 80.
    side = isqrt(CELL_ASPECT * (count + bound) - 1) + 1
    # H >= (B+T)/W and H <= (B+T)/(W-2)+2. Over 192 layouts (n=1..13),
    # offsets -1..2 from the crossing won every one (test oracle).
    candidates.extend(
        _lookup(*lookup, width)
        for lookup in lookups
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
            folds = (_lookup(*lookup, width) for lookup in lookups)
            best = min(best, *folds, key=balance_score)
    return best


def befunge_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_befunge(request.table)
    return befunge(request.table, request.width)
