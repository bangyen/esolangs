"""Befunge Boolean program generator: the grid is the lookup table.

The inputs add up to a cell's place, and ``g`` reads it.  Up to 80 answers are
the row below the code, or follow the code on its own row (:func:`_inlined`);
more are cut into rows of 80 and found by a division, or packed seven or six to
a character (:func:`_packed_befunge`).  Every cell is printable ASCII, as the
page's "rectangular grid of ASCII characters" has it (2026-12-31) and no source
holds a control code (2027-01-01).  Past two inputs a cell holds four answers,
at ``@`` to ``O``, and the last two inputs divide it by ``1+a`` and
``(1+b)**2`` (:func:`_nibbles`); where the table's bytes fit printable ASCII
under one offset, a byte holds eight and the last three divide it by
``1+a``, ``(1+b)**2`` and ``(1+c)**4`` (:func:`_byte8`).  Where few weighted
sums of the inputs decide the table, the answers are one a sum (majority at
n=12: 54 cells, 2026-12-26), and a table that few states answer walks their
cells, four commands an input (:func:`_walked`; two adjacent ones at n=12:
114).

Size:
    O(T) cells, O(n) executed commands, no branch or loop; n=4 parity: 22
    chars, n=10 random 1847: 307 chars, n=13 random 1847: 1,551 chars.
    Constants use 2n+5 cells/commands in one row.  Narrow requests fold
    within 80x25.  An answer prints as its character (``68*+,``), not by
    ``.``, which adds a space.

Raises:
    GeneratorCapError: more than thirteen inputs, past the 80x25 grid.

Decisions:
    A grid has no subtrees, so nothing folds or is shared.
"""

from __future__ import annotations

import re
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

#: A computed bit prints as its character, 48 more: ``.`` would add a space.
_END = "68*+,@"
#: A table cell is its answer's character.
_END_CELL = ",@"

#: Header cells beyond the input reads: narrow (single-digit columns), wide
#: (two-digit columns), packed (two-digit columns plus the seven-bit decode).
_BOUND_NARROW = 18
_BOUND_WIDE = 30
_BOUND_PACKED = 41

#: The bits a packed cell may hold answers in: seven under an offset, else six.
_WORDS = (7, 6)
#: Six answers a cell add bit 6, so the cell is at 64 to 126; all six, which
#: would be DEL, are ``?`` (63), the same mod 64, which is all the decode reads.
_HIGH = 64


def _six(word: int) -> str:
    """The printable cell of six answers ``word``."""
    return chr(_HIGH | word if word < 63 else word)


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
        grids.append(_lookup(table, reads, None))
        grids += _summed(weights, table), _walked(weights, table)
        grids += _byte8(weights, table)
        grids += _nibbles(weights, table)
        if len(table) <= 80:
            grids.append(_inlined(f"{reads}{{}}+0g{_END_CELL}".format, table))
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


def _push(value: int) -> str:
    """Push ``value`` as :func:`_short` does, or as one string character."""
    forms = [_short(value)]
    if 32 <= value <= 126 and value != 34:
        forms.append(f'"{chr(value)}"')
    return min(forms, key=len)


def _inlined(build: Callable[[str], str], data: str) -> str | None:
    """Return ``data`` on the code's own row, after the least column it fits.

    ``build`` takes the push of that column and returns the code; the gap
    after its ``@`` is padding and never runs.
    """
    column = len(build(_push(0)))
    while column <= 80 and len(code := build(_push(column))) > column:
        column += 1
    if column + len(data) > 80:
        return None
    return code.ljust(column) + data


def _byte_words(
    weights: Sequence[int], table: str, select: int = 3
) -> tuple[int, int, list[int]] | None:
    """Return the column and row bits and ``2**select`` answers a cell, or none.

    The last ``select`` kept inputs choose a bit by dividing the cell by
    ``1+a``, ``(1+b)**2`` and ``(1+c)**4``; the earlier ones index the cell.
    """
    index = sum(map(bool, weights)) - select
    # Past ten index bits the grid passes 64x16 (eight a cell: 13 inputs, where
    # the torus cap has refused the table).
    if not 0 <= index <= 10:
        return None
    words = [0] * (1 << index)
    for row, answer in enumerate(table):
        if answer == "1":
            low = row & (1 << select) - 1
            bit = sum((low >> select - 1 - j & 1) << j for j in range(select))
            words[row >> select] |= 1 << bit
    columns = min(6, index)
    return columns, index - columns, words


#: The page's playfield is "a rectangular grid of ASCII characters": a cell
#: is printable ASCII, space to ``~``, as no generated source holds a control
#: code (docs/limitations.md, 2027-01-01).
_CELLS = frozenset(range(32, 127))
#: The divisions by the last three kept inputs, then the answer printed.
_SELECT = ("&1+/", "&1+:*/", "&1+:*:*/")


def _byte_reads(
    weights: Sequence[int], split: int, middle: str, fetch: str, select: int = 3
) -> str:
    """Return the reads, the cell fetched and the bit printed.

    The index inputs make two numbers, the second from the ``split``-th on,
    with ``middle`` after the first; ``fetch`` comes before the divisions by
    the last ``select`` inputs.
    """
    code, at = "", 0
    index = sum(map(bool, weights)) - select
    for weight in weights:
        if not weight:
            code += "&$"
            continue
        if at < index:
            code += "&" if at in (0, split) else "2*&+"
            code += middle if at == split - 1 else ""
        else:
            code += (fetch if at == index else "") + _SELECT[at - index]
        at += 1
    return code + "2%" + _END


def _cell_grids(
    weights: Sequence[int],
    found: tuple[int, int, list[int]],
    add: str,
    select: int,
) -> list[str]:
    """Return the grid of ``found``'s cells below the code, and on its row.

    Up to six index inputs pick the column, the rest the row below the code;
    with no row bits the cells may also follow the code on its row
    (:func:`_inlined`).  ``add`` follows the fetch.
    """
    columns, rows, cells = found
    lead = "" if columns else "0"
    fetch = lead + ("1+g" if rows else "1g") + add
    code = _byte_reads(weights, columns, "", fetch, select)
    # At most 13 inputs keep the code to 80 columns; 81 needs 22.
    assert len(code) <= 80, "the byte lookup's code passes 80 columns"
    out = [
        "\n".join(
            [
                code,
                *(
                    "".join(chr(cells[x << rows | y]) for x in range(1 << columns))
                    for y in range(1 << rows)
                ),
            ]
        )
    ]
    if not rows and (
        row := _inlined(
            lambda column: _byte_reads(
                weights, columns, "", f"{lead}{column}+0g{add}", select
            ),
            "".join(map(chr, cells)),
        )
    ):
        out.append(row)
    return out


def _byte8(weights: Sequence[int], table: str) -> list[str]:
    """Return lookups of eight answers a byte under one offset ``k``.

    A cell holds its byte less ``k``, mod 256; ``k`` is the cheapest push in
    0..255 that leaves every cell printable ASCII.  Bytes that no 95 in a
    row of the circle hold have none (random n=6: most tables).
    """
    if (found := _byte_words(weights, table)) is None:
        return []
    columns, rows, words = found
    best: tuple[str, list[int]] | None = None
    # A fixed list of 256 offsets, so the pick always finishes; any offset it
    # keeps is correct, since 256 is even over every power to 128.
    for k in range(256):
        cells = [(word - k) % 256 for word in words]
        if not _CELLS.issuperset(cells):
            continue
        add = _push(k) + "+" if k else ""
        if best is None or len(add) < len(best[0]):
            best = add, cells
            if not k:
                break
    if best is None:
        return []
    add, cells = best
    return _cell_grids(weights, (columns, rows, cells), add, 3)


def _nibbles(weights: Sequence[int], table: str) -> list[str]:
    """Return lookups of four answers a cell, at 64 to 79 (``@`` to ``O``).

    The last two kept inputs divide the cell by ``1+a`` and ``(1+b)**2``;
    bit 6 keeps every cell a letter or ``@``, so no offset is needed.
    """
    if (found := _byte_words(weights, table, 2)) is None:
        return []
    columns, rows, words = found
    return _cell_grids(
        weights, (columns, rows, [_HIGH | word for word in words]), "", 2
    )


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
    # Its character as a product, which folds where string mode would not.
    header = "&$" * inputs + _short(ord(bit)) + _END_CELL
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
    while len(chunks := _chunks(build(_literal(count)), step)) != count:
        count = len(chunks)
    folded = []
    for row, chunk in enumerate(chunks):
        payload = chunk.ljust(step)
        folded.append(
            ">" + payload + "v" if row % 2 == 0 else "v" + payload[::-1] + "<"
        )
    return folded


#: A pushed character (``"B"``) and any other one cell.
_TOKEN = re.compile('"."|.', re.DOTALL)


def _chunks(header: str, step: int) -> list[str]:
    """Cut ``header`` into rows of at most ``step`` cells, no ``"c"`` across two.

    Split, the turn between would be pushed in string mode, not run: sparse
    n=8 at width 8 answered 0 on row 2 (2027-01-01).
    """
    chunks = [""]
    for token in _TOKEN.findall(header):
        if len(chunks[-1]) + len(token) > step:
            chunks.append("")
        chunks[-1] += token
    return chunks


def _packed_befunge(truth_table: str, reads: str, width: int | None) -> str:
    """Return the smallest lookup of seven or six answers a cell in the torus."""
    return min(
        (
            _packed_grid(reads, width, word, add, cells)
            for word, add, cells in _packings(truth_table)
        ),
        key=_area,
    )


def _packed_grid(reads: str, width: int | None, word: int, add: str, cells: str) -> str:
    """Return a lookup of ``word`` answers a cell within the fixed torus.

    Row ``r``'s cell is ``r // word`` past the divisors, which are the first
    cells below the header; the one at ``r % word`` brings the answer to the
    cell's low bit, once ``add`` has restored the cell's word.
    """
    count = word + len(cells)
    # Two-digit columns and a single-digit header offset cost 41 cells
    # beyond the input fold. Narrow layouts reserve the longer offset below;
    # the floor keeps header plus payload within the 25-row torus.
    bound = len(reads) + _BOUND_PACKED + len(add)
    # The divisors share a row.
    requested = 80 if width is None else max(width, word)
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
            f"{reads}:{word}%{rows}g58*-\\{word}/{word}+"
            f":{literal}%\\{literal}/{rows}+g{add}\\/2%{_END}"
        ),
        columns,
    )
    # What divides a cell for each answer it holds, printable at 40 over.
    data = "".join(chr(40 + (1 << bit)) for bit in range(word)) + cells
    folded.extend(data[base : base + columns] for base in range(0, count, columns))
    return "\n".join(folded)


def _packed_count(answers: int) -> int:
    """Return the cells ``answers`` take packed six a cell, the divisors among them."""
    return _WORDS[-1] - (-answers // _WORDS[-1])


def _packings(table: str) -> list[tuple[int, str, str]]:
    """Return each packing of ``table``: answers a cell, the offset's add, cells.

    Seven answers a cell hold their word less ``k``, mod 128, for the cheapest
    push ``k`` that leaves every cell printable, where one does.  Six a cell
    always serve (:func:`_six`).
    """
    words = {
        size: [
            sum(
                1 << bit
                for bit, at in enumerate(table[start : start + size])
                if at == "1"
            )
            for start in range(0, len(table), size)
        ]
        for size in _WORDS
    }
    out = [(6, "", "".join(map(_six, words[6])))]
    best: tuple[str, list[int]] | None = None
    # A fixed list of 128 offsets, so the pick always finishes; 128 is even
    # over every power to 64, so the low seven bits come back.
    for k in range(128):
        cells = [(word - k) % 128 for word in words[7]]
        if not _CELLS.issuperset(cells):
            continue
        add = _push(k) + "+" if k else ""
        if best is None or len(add) < len(best[0]):
            best = add, cells
            if not k:
                break
    if best is not None:
        out.append((7, best[0], "".join(map(chr, best[1]))))
    return out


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
        # row stays, though ``&$&$&$&$&$&68*+,@`` has the longer side.
        for width in range(8, min(80, balance_score(best)[0]) + 1):
            folds = (_lookup(*lookup, width) for lookup in lookups)
            best = min(best, *folds, key=balance_score)
    return best


def befunge_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_befunge(request.table)
    return befunge(request.table, request.width)
