"""Fish Boolean program generator: the truth table sits in the codebox.

The raw input bytes fold into a row index, one subtraction clears their 48s
(:func:`_summed`), ``g`` reads the answer and ``o`` prints it.  Every program
is one row, the table past its ``;``.  For table 0001 at n=2:

    i2*i+ad*-0go; 0001

Inputs that interchange add their bytes, times a weight a class where there
are more classes than one, over an entry a sum; a weight may be negative
([ablations.symmetric_count]; n=12: middle band 44 cells).  From n=7 a table
usually packs eight entries a cell ([ablations.packed_cells]): the raw bytes of
all but the last three kept inputs, less one literal, are the cell's column,
and those three build the divisor ``2**b`` themselves
([ablations.squared_divisor_20261228]); their 48s are folded into the literal
([ablations.raw_packed_reads_20261228]).
A table that few states answer (:mod:`esolangs.generation.machine`) walks
their cells, four commands an input (:func:`_walked`; n=12 two adjacent ones:
91 cells against 579).

Narrow widths fold the table into a block of columns, which the fish reaches
by snaking down.

Size:
    O(T) generic default: about T/8 cells; n=16 parity: 56 chars,
    n=10 random 1847: 187 chars.
    Constants use 2n+3 cells/commands in one row, with
    7+bl(2n+3)+bl(n) written bits; narrow requests snake or use one column.

Decisions:
    A table has no subtrees to fold or share.  ``balance=True`` also folds the
    packed row into a snake over a block of cells
    ([ablations.balance_packed_fold]). Beyond binary64 coordinate precision,
    plain lookup or integer-coordinate folds preserve correctness.
"""

from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, packed_cells
from esolangs.generation.machine import machine, state_cells
from esolangs.generation.projection import input_weights, signed_sums, weighted_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program


def fish(truth_table: str, width: int | None = None) -> str:
    """Return a Fish lookup in one row, or folded into at least three columns."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, bit, width)
    # An ignored input is read and dropped; the table indexes the rest.
    projected = input_weights(truth_table, n)
    weights, table = projected
    lines = [
        _summed(weights, table),
        _packed(weights, _lookup_cells(table)),
        _walked(weights, table),
        *(_summed(*found[::2], found.low) for found in signed_sums(projected)),
    ]
    default = min(filter(None, lines), key=len)
    if width is None or len(default) <= width:
        return default
    columns = 1 << (min(max(1, width - 2), len(table)).bit_length() - 1)
    return _folded(_lookup_reads(weights), table, columns)


def _walked(weights: tuple[int, ...], table: str) -> str:
    """The line that walks a state machine's cells, or nothing without one.

    A state is a character 48 under the column of its cells, so ``+0g`` turns
    it and a raw byte into the next, and ``'2'+0g`` into the answer.
    """
    if (found := machine(table)) is None:
        return ""
    code = "".join("i+0g" if weight else "i~" for weight in weights) + "'2'+0go;"
    # Codes one over a multiple of 3 miss the quote, 39, and the soft hyphen, 173.
    # They start past the space, or past the controls that end at 160.
    code_point = max(34, len(code) - 45)
    code_point += (1 - code_point) % 3
    if code_point + 3 * len(found.answers) > 129:
        code_point = max(163, code_point)
    first = code_point + 48
    return f"'{chr(first - 48)}'{code}".ljust(first) + state_cells(found, first, 48)


def _summed(weights: tuple[int, ...], table: str, low: int = 0) -> str:
    """Index ``table`` by the weighted sum of the raw bytes, on one line.

    Every byte is 48 over its bit, so one subtraction of 48 times the weights'
    sum, less the table's column, replaces a ``68*-`` a read.
    """
    reads = _weighed(weights)
    offset = 48 * sum(weights) + low
    column = len(reads) + len("-0go;")
    while True:
        shift = offset - column
        # A lone input behind many ignored ones has its column past its 48.
        sign = "-" if shift >= 0 else "+"
        code = f"{reads}{_literal(abs(shift))}{sign}0go;"
        if len(code) <= column:
            return code.ljust(column) + table
        column += 1


def _weighed(weights: tuple[int, ...]) -> str:
    """Leave the raw bytes' weighted sum."""
    # Bytes ignored before the first one kept stay under the sum.
    # ``N`` negates; before an addition it makes that a subtraction.
    reads = weighted_sum(
        weights,
        lambda factor: (
            (f"{_literal(abs(factor))}*" if abs(factor) > 1 else "")
            + "N" * (factor < 0)
        ),
        read="i",
        skip="i~",
        lead="i",
    )
    return reads.replace("N+", "-").replace("N", "0$-")


def _literal(value: int) -> str:
    """Return the shortest of :func:`_small` and a quoted printable character."""
    small = _small(value)
    # A quoted quote would close itself.
    if (
        len(small) > 3
        and value != ord("'")
        and value < 0x110000
        and chr(value).isprintable()
    ):
        return f"'{chr(value)}'"
    return small


def _small(value: int) -> str:
    """Return the shortest of a hex digit, a product of two, or that plus one."""
    forms = [_number(value)]
    for a in range(2, 16):
        q, r = divmod(value, a)
        if 2 <= q <= 15 and r <= 15:
            forms.append(f"{a:x}{q:x}*" + (f"{r:x}+" if r else ""))
    return min(forms, key=len)


def _lookup_reads(weights: tuple[int, ...]) -> str:
    return "".join("i68*-$2*+" if weight else "i~" for weight in weights)


def _constant(inputs: int, bit: str, width: int | None) -> str:
    """Read/drop each byte, print the digit, and halt; fold only when needed."""
    code = "i~" * inputs + bit + "n;"
    if width is None or len(code) <= width:
        return code
    if width < 3:
        return "\n".join("v" + code)
    payload = width - 2
    rows = []
    for row, offset in enumerate(range(0, len(code), payload)):
        part = code[offset : offset + payload].ljust(payload)
        rows.append(">" + part + "v" if row % 2 == 0 else "v" + part[::-1] + "<")
    return "\n".join(rows)


#: Table entries a packed cell carries, a byte of them.  Its code is 256 over the
#: byte, past every control and line break, and 256 is even over each power.
_WORD = 8
_BASE = 256
#: Every integer up to this magnitude is exact in the division result.
_EXACT = 1 << 53
#: Printable at this offset, a product of two digits.
_POWERS = "".join(chr(40 + (1 << bit)) for bit in range(_WORD))
#: The last inputs kept, which build the divisor ``2**b`` themselves.
_LOW = 3


def _packed_reads(reads: str) -> str:
    """Leave row-48: each ASCII read cancels one doubled -48 offset."""
    return "068*-" + reads.replace("i68*-$2*+", "2*i+")


def _lookup_cells(table: str) -> str:
    cells = packed_cells(table, _WORD, complement=True)
    return cells.translate({byte: byte + _BASE for byte in range(256)})


def _raw(weights: tuple[int, ...]) -> str:
    """Leave the raw bytes in Horner order: the row plus 48 times ``2**m - 1``."""
    return "".join(
        "i~" if not weight else "2*i+" if any(weights[:at]) else "i"
        for at, weight in enumerate(weights)
    )


def _packed(weights: tuple[int, ...], cells: str) -> str:
    """Return one row: the code, then the packed table past its ``;``, unrun.

    Cell ``q`` holds entries ``8q`` to ``8q + 7`` complemented, so the row
    splits into the cell and a bit ``b``; the cell over ``2**b``, mod 2, is
    under 1 exactly when the entry is 1.  Past three kept inputs the last
    three build ``2**b`` (:func:`_squared`); else the row splits at 8 and
    eight powers of two sit before the cells.
    """
    if squared := _squared(weights, cells):
        return squared
    head = f"{_raw(weights)}:{_WORD}%:@-{_WORD},"
    # The raw row's 48s are a multiple of 8: the bit is unchanged and the
    # cell is 6 times ``2**m - 1`` over q, which one literal takes off.
    offset = 6 * ((1 << sum(map(bool, weights))) - 1)
    # ``85*`` is the powers' 40; 24 = the tail and a three-character literal.
    tail = "+0g85*-,2%1(n;"
    start = len(head) + 24
    while True:
        shift = offset - (start + _WORD)
        column = _literal(abs(shift)) + ("-" if shift >= 0 else "+")
        code = f"{head}{column}0g${_literal(start)}{tail}"
        if len(code) <= start:
            break
        start += 1
    # The float quotient and every coordinate must stay exact.
    if max(offset, start + _WORD) + len(cells) > _EXACT:
        return ""
    return code.ljust(start) + _POWERS + cells


def _squared(weights: tuple[int, ...], cells: str) -> str:
    """Return the row whose last three kept inputs build ``2**b``; else nothing.

    ``i'/'-`` is 1 or 2, and squaring between them, ``x:*y*:*z*``, leaves
    ``2**(4x+2y+z)``.  The others' raw bytes, less one literal, are the cell's
    column, an integer, so the code needs no split, no powers and no guard.
    """
    kept = [at for at, weight in enumerate(weights) if weight]
    if len(kept) <= _LOW:
        return ""
    low = kept[-_LOW]
    factors = iter(("i'/'-:*", "i'/'-*:*", "i'/'-*"))
    high = _raw(weights[:low])
    tail = (
        "0g"
        + "".join(next(factors) if weight else "i~" for weight in weights[low:])
        + ",2%1(n;"
    )
    offset = 48 * ((1 << len(kept) - _LOW) - 1)
    start = len(high) + len(tail) + 2
    while True:
        shift = offset - start
        column = _literal(abs(shift)) + ("-" if shift >= 0 else "+")
        code = high + column + tail
        if len(code) <= start:
            return code.ljust(start) + cells
        start += 1


def _integer_coordinates(reads: str, columns: int) -> str:
    """Split essential bits at a power-of-two column into integer coordinates."""
    tokens = ["i" + part for part in reads.split("i")[1:]]
    count = sum(token != "i~" for token in tokens)
    high = max(0, count - (columns.bit_length() - 1))
    code = ["0"]
    done = 0
    split = False
    for token in tokens:
        if token != "i~":
            if done == high and not split:
                code.append("0")
                split = True
            done += 1
        code.append(token)
    if not split:
        code.append("0")
    return "".join(code) + "$"


def _folded(reads: str, truth_table: str, columns: int) -> str:
    """Return the program as a snake of ``columns`` cells over the table's block.

    Row ``r`` of the block holds entries ``r*c`` to ``r*c + c - 1``, so index
    ``i`` is at ``(i % c, height + i // c)``.  The rows of code alternate
    ``>...v`` and ``v...<``, so the fish swims down through them.
    """
    divisor = "1" + "2*" * (columns.bit_length() - 1)
    # i -> i%c, i//c: the column, then (i - i%c) / c, exact as c divides it.
    body = "0" + reads + ":" + divisor + "%$:" + divisor + "%-" + divisor + ","
    tail = "+g68*-n;"
    # The height literal pushes h, so the code (literal included) must fit h rows.
    # One hex digit up to 15 rows, else a*b with a = ceil(sqrt(rows)) up to 225,
    # else a doubling literal at a power of two.

    def plan(prefix: str) -> tuple[int, str]:
        def rows_for(extra: int) -> int:
            return -(-(len(prefix) + extra + len(tail)) // columns)

        if rows_for(1) <= 15:
            height = rows_for(1)
            return height, f"{height:x}"
        if rows_for(3) <= 225:
            need = rows_for(3)
            first = isqrt(need - 1) + 1
            second = -(-need // first)
            return first * second, f"{first:x}{second:x}*"
        height = 1 << (2 * len(prefix) // columns + 32).bit_length()
        return height, "1" + "2*" * (height.bit_length() - 1)

    height, literal = plan(body)
    if height + (len(truth_table) - 1) // columns > _EXACT:
        body = _integer_coordinates(reads, columns)
        height, literal = plan(body)
    body += literal + tail
    rows: list[str] = []
    for offset in range(0, len(body), columns):
        chunk = body[offset : offset + columns].ljust(columns)
        rows.append(
            ">" + chunk + "v" if len(rows) % 2 == 0 else "v" + chunk[::-1] + "<"
        )
    rows.extend([""] * (height - len(rows)))
    rows.extend(
        truth_table[offset : offset + columns]
        for offset in range(0, len(truth_table), columns)
    )
    return "\n".join(rows)


def _number(value: int) -> str:
    """Return a Fish literal for ``value``: a hex digit, else doubling."""
    if value <= 15:
        return f"{value:x}"
    return _number(value // 2) + "2*" + ("1+" if value % 2 else "")


def _packed_folded(reads: str, truth_table: str, columns: int) -> str:
    """Return the packed table folded: a snake of code over a ``columns`` block.

    The eight powers of two sit in the row below the code, the packed cells in
    ``columns``-wide rows under them; an index ``i`` of a cell is at
    ``(i % c, rows + 1 + i // c)``.  Rows of code alternate as in :func:`_folded`.
    """
    width = _number(columns)
    rows = 1
    while True:
        # Cell i -> (i % c, rows + 1 + i // c); a power b -> (b, rows).
        coordinates = f":{width}%:@-{width},{_number(rows + 1)}+g"
        # Undo the six-word offset before splitting the cell coordinates.
        body = (
            f"{_packed_reads(reads)}:{_WORD}%:@-{_WORD},6+{coordinates}"
            f"${_number(rows)}g85*-,2%1(n;"
        )
        if -(-len(body) // columns) <= rows:
            break
        rows += 1
    quotient = (len(truth_table) - 1) // _WORD
    if max(quotient, columns, rows + 1 + quotient // columns) > _EXACT:
        # The packed float is no longer exact; an unpacked power-of-two fold
        # can split its integer index before converting a smaller quotient.
        return _folded(reads, truth_table, 1 << (columns.bit_length() - 1))
    cells = _lookup_cells(truth_table)
    snake: list[str] = []
    for offset in range(0, len(body), columns):
        chunk = body[offset : offset + columns].ljust(columns)
        snake.append(
            ">" + chunk + "v" if len(snake) % 2 == 0 else "v" + chunk[::-1] + "<"
        )
    snake.extend([""] * (rows - len(snake)))
    snake.append(_POWERS)
    snake.extend(
        cells[offset : offset + columns] for offset in range(0, len(cells), columns)
    )
    return "\n".join(snake)


def balance_fish(truth_table: str, default: str | None = None) -> str:
    """Minimize rendered side over four packed or precision-safe folds.

    Widths lie near ``sqrt(2 * length)`` ([ablations.balance_packed_fold]);
    unpacked folds are reserved for coordinates beyond binary64 precision.
    """
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        if default is None:
            default = _constant(n, bit, None)
        # W = 2*ceil(L/(W-2)); the crossing is 1+sqrt(1+2L).
        side = 1 + isqrt(1 + 2 * (2 * n + 3))
        candidates = [default, _constant(n, bit, 1)]
        candidates.extend(
            _constant(n, bit, max(3, width)) for width in range(side - 1, side + 4)
        )
        return min(candidates, key=balance_score)
    weights, table = input_weights(truth_table, n)
    reads = _lookup_reads(weights)
    root = (2 * _split_length(reads, _lookup_cells(table), len(table))) ** 0.5
    candidates = [fish(truth_table) if default is None else default]
    candidates.extend(
        _packed_folded(reads, table, max(4, round(root * scale)))
        for scale in (0.9, 1.0, 1.1, 1.2)
    )
    return min(candidates, key=balance_score)


def _split_length(reads: str, cells: str, entries: int) -> int:
    """Return the length of the snake's code unfolded, the powers and the cells.

    The code is the snake's own seeded split, its column a closed form whose
    literal appears twice; past exact coordinates, the plain table's length.
    """
    bare = len(_packed_reads(reads)) + len(":8%:@-8,e++0g$+0g85*-,2%1(n;")
    start, literal = _column(bare + _WORD)
    if bare + 2 * len(literal) > start:
        start, literal = _column(bare + 2 * len(literal))
    if max(start + 14, start + _WORD + len(cells) - 1) > _EXACT:
        return entries
    return start + _WORD + len(cells)


def _column(least: int) -> tuple[int, str]:
    """Return the first closed-form column at or past ``least`` and its literal.

    ``f*k`` reaches 225 in three characters; past it, a power of two.
    """
    k = -(-least // 15)
    if k <= 15:
        return 15 * k, f"f{k:x}*"
    m = least.bit_length()
    return 1 << m, "1" + "2*" * m


def fish_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_fish(request.table)
    return fish(request.table, request.width)
