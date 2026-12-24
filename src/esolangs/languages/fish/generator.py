"""Fish Boolean program generator: the truth table sits in the codebox.

Plain lookup normalizes ASCII bits with ``68*-`` and folds them into a row
(``$2*+``). Packed lookup instead folds raw ASCII from -48, leaving row-48;
coordinate offsets restore the address. ``g`` reads and ``n`` prints.
For table 0010 at n=2 and width=80:

    0i68*-$2*+i68*-$2*+1g68*-n;
    0010

Narrow widths fold the table into a block of columns, which the fish reaches
by snaking down.  A parity table needs no table at all, and another symmetric
one adds its bytes over m + 1 entries ([ablations.symmetric_count]); inputs
that interchange only within classes add theirs times a weight a class.  The
bytes stay raw and one subtraction clears their 48s (:func:`_summed`; n=12:
middle band 44 cells, two classes of six 82).  So does the row index of any
other table through n=5 (n=4 random: 35 cells against 56 packed).  From n=6 the
generic default is one row while coordinates are exact: the code, six powers of
two, and six entries a cell ([ablations.packed_row]).  A constant half of the
first input is raced as the live half plus one cell its rows are steered to;
with neither half constant, a constant quarter of the first two inputs is too.
A table that few states answer (:mod:`esolangs.generation.machine`) walks
their cells, four commands an input (:func:`_walked`; n=12 two adjacent ones:
92 cells against 654), in any named order: the bytes of one number wait on the
stack for the other's (two 6-bit numbers sharing a bit: 95 cells against 405).
Where the leading inputs leave only two tables, one row finds which and the
later inputs index it (:func:`_split`).

Size:
    O(T) generic default: about T/6 cells while packed coordinates are exact,
    then T cells with integer addressing; n=16 parity: 71 chars,
    n=10 random 1847: 267 chars.
    Constants use 2n+3 cells/commands in one row, with
    7+bl(2n+3)+bl(n) written bits; narrow requests snake or use one column.

Decisions:
    A table has no subtrees to fold or share.  ``balance=True`` also folds the
    packed row into a snake over a block of cells
    ([ablations.balance_packed_fold]). Beyond binary64 coordinate precision,
    plain lookup or integer-coordinate folds preserve correctness.
"""

from collections.abc import Callable, Iterator, Sequence
from functools import cache
from math import isqrt

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output, packed_cells
from esolangs.generation.machine import machine, state_cells
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
    split_lookups,
    symmetric_lookup,
    weighted_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program


def fish(truth_table: str, width: int | None = None) -> str:
    """Return a Fish lookup grid; lookup folds need three columns; parity uses one."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, bit, width)
    # A one-column parity program fits any width; at n=10 it is 24 cells
    # against the lookup's 2,050 (default) and 3,435 (width 3).
    bias = parity_bias(truth_table)
    if bias is not None:
        return _parity(n, bias)
    table = truth_table
    # An ignored input is read and dropped; the table indexes the rest.
    projected = input_weights(truth_table, n)
    weights, truth_table = projected
    reads = _lookup_reads(weights)
    header = "0" + reads + "1g68*-n;"
    if width is None:
        default = _default_lookup(
            projected, header + "\n" + truth_table, _packed(reads, truth_table)
        )
        folds = [_folded_half(*fold) for fold in _constant_halves(table, n)]
        folds += [_folded_quarter(*fold, n) for fold in _constant_quarters(table, n)]
        return min([default, *filter(None, folds), *_split(projected)], key=grid_rank)
    if max(len(header), len(truth_table)) <= width:
        return header + "\n" + truth_table
    columns = 1 << (min(max(1, width - 2), len(truth_table)).bit_length() - 1)
    return _folded(reads, truth_table, columns)


def _split(projected: WeightedLookup) -> list[str]:
    """The grids that look two halves up in turn.

    The first table's ``2`` or ``3``, modulo 6, is the row the later inputs
    index (:func:`~esolangs.generation.projection.split_lookups`).
    """
    grids = []
    for split in split_lookups(projected, lambda lookup: len(lookup.table)):
        first, blocks = split.first, split.blocks()
        lead = max(i for i, weight in enumerate(first.weights) if weight) + 1
        code = _shifted(first.weights[:lead]) + "1g6%"
        # The sum leaves what it reads before its first input on the stack.
        start = next(i for i, weight in enumerate(split.second.weights) if weight)
        code += "i~" * (start - lead)
        code += _shifted(split.second.weights[start:]) + "$go;"
        rows = (first.table.translate(str.maketrans("01", "23")), *blocks)
        grids.append("\n".join([code, *rows]))
    return grids


def _shifted(weights: tuple[int, ...]) -> str:
    """Leave the raw bytes' weighted sum over the least row's."""
    offset = sum(48 * weight + min(weight, 0) for weight in weights)
    sign = "-" if offset >= 0 else "+"
    return _weighed(weights) + f"{_literal(abs(offset))}{sign}"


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


def _folded_half(live: str, side: int, digit: str) -> str:
    """Pack the live half and the digit at index X, steering the constant side to X.

    The first input leaves c = [bit == side] under the live row r - 48;
    ``:@X$-*+`` makes it r - 48 + c(X - (r - 48)), so the constant side reads
    entry X, the one past the live half.
    """
    weights, table = input_weights(live, len(live).bit_length() - 1)
    target = _number(len(table)) + "68*-"
    flag = "i68*-" if side else "i77*$-"
    return _packed(
        _lookup_reads(weights), table + digit, steer=(flag, f":@{target}$-*+")
    )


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


def _folded_quarter(live: str, q: int, digit: str, n: int) -> str:
    """Pack three live quarters and the digit at X, steering quarter q to X.

    The first two inputs give j = 2b0 + b1, then c = [j == q] under the live
    quarter's index j - [j > q], which seeds the remaining reads.
    """
    target = _number(len(live)) + "68*-"
    head = f"i68*-2*i68*-+:{q}=$:{q})-"
    reads = _lookup_reads((1,) * (n - 2))
    return _packed(reads, live + digit, steer=(head, f":@{target}$-*+"), seeded=True)


def _default_lookup(projected: WeightedLookup, plain: str, packed: str) -> str:
    weights, table = projected
    # Through five inputs one line beats packing: n=4 random area -37%.
    plain = min(plain, _summed(weights, table), key=grid_rank)
    # Symmetric within classes of inputs: each bit is scaled by its class's
    # weight, and the entries are a count a class.
    symmetric = symmetric_lookup(projected)
    if symmetric is None:
        for lookup in signed_sums(projected):
            plain = min(plain, _summed(*lookup[::2], lookup.low), key=grid_rank)
    else:
        # A symmetric table adds its bits and indexes m + 1 entries
        # ([ablations.symmetric_count]).
        plain = min(plain, _summed(*symmetric), key=grid_rank)
    # Area decides; packing can cost more text at low arities.
    return min([packed, plain, *_walked(weights, table)], key=grid_rank)


def _walked(weights: tuple[int, ...], table: str) -> list[str]:
    """The lines that walk a state machine's cells, one an order of the inputs.

    A state is a character 48 under the column of its cells, so ``+0g`` turns
    it and a raw byte into the next, and ``'2'+0g`` into the answer.
    """
    grids, orders = [], list(named_orders(range(sum(map(bool, weights)))))
    for at, (order, (before, after)) in enumerate(
        zip(orders, _orders(weights), strict=True)
    ):
        if (
            order in orders[:at]
            or (found := machine(read_at(table, order, len(order)))) is None
        ):
            continue
        tail = "'2'+0go;"
        first = max(48 + 35, len(before + after) + len(tail) + 3)
        while chr(first - 48) == "'" or not all(
            chr(first - 48 + 3 * state).isprintable()
            for state in range(len(found.answers))
        ):
            first += 1
        code = f"{before}'{chr(first - 48)}'{after}{tail}"
        grids.append(code.ljust(first) + state_cells(found, first, 48))
    return grids


def _orders(weights: tuple[int, ...]) -> Iterator[tuple[str, str]]:
    """Yield what runs before and after the start state for each named order.

    Bytes read before it wait under the state: ``+`` takes the last of them
    and ``{+`` the first, so one number's wait for the other's.
    """

    def reads(some: Sequence[int], turn: str = "") -> str:
        return "".join("i" + turn if weight else "i~" for weight in some)

    kept = [at for at, weight in enumerate(weights) if weight]
    half = (len(kept) + 1) // 2
    # An odd input out is the first number's last.
    odd = "{+0g" * (len(kept) % 2)
    first, later = weights[: kept[half - 1] + 1], weights[kept[half - 1] + 1 :]
    yield "", reads(weights, "+0g")
    yield reads(first), reads(later, "\0").replace("i\0", "{+0gi+0g") + odd
    yield reads(weights), "+0g" * len(kept)
    yield reads(first) + "r" + reads(later), odd + "+0g{+0g" * (len(kept) // 2)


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
    if len(small) > 3 and value < 0x110000 and chr(value).isprintable():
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


#: Table entries a packed cell carries, and the code of its all-ones word:
#: 64 printable codes from 35 skip DEL ([ablations.packed_row]).
_WORD = 6
_BASE = 35
#: Every integer up to this magnitude is exact in the division result.
_EXACT = 1 << 53


def _column(least: int) -> tuple[int, str]:
    """Return the first closed-form column at or past ``least`` and its literal.

    ``f*k`` reaches 225 in three characters; past it, a power of two.
    """
    k = -(-least // 15)
    if k <= 15:
        return 15 * k, f"f{k:x}*"
    m = least.bit_length()
    return 1 << m, "1" + "2*" * m


def _packed_reads(reads: str) -> str:
    """Leave row-48: each ASCII read cancels one doubled -48 offset."""
    return "068*-" + reads.replace("i68*-$2*+", "2*i+")


def _lookup_cells(table: str) -> str:
    return packed_cells(table, _WORD, offset=_BASE, complement=True)


def _packed(
    reads: str,
    truth_table: str,
    *,
    pack: Callable[[], str] | None = None,
    steer: tuple[str, str] = ("", ""),
    seeded: bool = False,
) -> str:
    """Return one row: the code, then six powers of two, then the packed table.

    Cell ``q`` holds entries ``6q`` to ``6q + 5`` complemented, so the row
    splits into the cell and a bit ``b``; the cell over ``2**b``, mod 2, is
    under 1 exactly when the entry is 1.  The cells sit past ``;``, unrun.
    """
    # The raw index is r-48: mod6 is unchanged, quotient is q-8.
    # A seeded prefix leaves the leading row itself, so -48 is subtracted from it.
    rows = _packed_reads(reads)[1:] if seeded else _packed_reads(reads)
    head = f"{steer[0]}{rows}{steer[1]}:{_WORD}%:@-{_WORD},"
    # ``57*`` is _BASE, ``88*`` the powers' 64.
    # 14 = the six power cells plus the eight-word coordinate offset.
    middle, tail = "e++0g57*-$", "+0g88*-,2%1(n;"
    bare = len(head) + len(middle) + len(tail)
    # The literal appears twice, and its length can move the column.
    start, literal = _column(bare + 6)
    if bare + 2 * len(literal) > start:
        start, literal = _column(bare + 2 * len(literal))
    code = head + literal + middle + literal + tail
    # Both the converted offset and every float coordinate must stay exact.
    if max(start + 14, start + 6 + (len(truth_table) - 1) // _WORD) > _EXACT:
        # A steered table has no plain fallback: it leaves the race.
        return "" if steer[0] else "0" + reads + "1g68*-n;\n" + truth_table
    cells = _lookup_cells(truth_table) if pack is None else pack()
    powers = "".join(chr(64 + (1 << bit)) for bit in range(_WORD))
    return code.ljust(start) + powers + cells


def _parity(n: int, bias: int) -> str:
    """Return the sum of the inputs mod 2, one command per row.

    ASCII ``0`` is even, so the characters' sum already has the bits' parity.
    """
    return "\n".join("vi" + "i+" * (n - 1) + "2%" + ("0=" if bias else "") + "n;")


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


def _packed_folded(
    reads: str, truth_table: str, columns: int, *, pack: Callable[[], str] | None = None
) -> str:
    """Return the packed table folded: a snake of code over a ``columns`` block.

    The six powers of two sit in the row below the code, the packed cells in
    ``columns``-wide rows under them; an index ``i`` of a cell is at
    ``(i % c, rows + 1 + i // c)``.  Rows of code alternate as in :func:`_folded`.
    """
    width = _number(columns)
    rows = 1
    while True:
        # Cell i -> (i % c, rows + 1 + i // c); a power b -> (b, rows).
        coordinates = f":{width}%:@-{width},{_number(rows + 1)}+g"
        # Undo the eight-word offset before splitting the cell coordinates.
        body = (
            f"{_packed_reads(reads)}:{_WORD}%:@-{_WORD},8+{coordinates}"
            f"57*-${_number(rows)}g88*-,2%1(n;"
        )
        if -(-len(body) // columns) <= rows:
            break
        rows += 1
    quotient = (len(truth_table) - 1) // _WORD
    if max(quotient, columns, rows + 1 + quotient // columns) > _EXACT:
        # The packed float is no longer exact; an unpacked power-of-two fold
        # can split its integer index before converting a smaller quotient.
        return _folded(reads, truth_table, 1 << (columns.bit_length() - 1))
    cells = _lookup_cells(truth_table) if pack is None else pack()
    powers = "".join(chr(64 + (1 << bit)) for bit in range(_WORD))
    snake: list[str] = []
    for offset in range(0, len(body), columns):
        chunk = body[offset : offset + columns].ljust(columns)
        snake.append(
            ">" + chunk + "v" if len(snake) % 2 == 0 else "v" + chunk[::-1] + "<"
        )
    snake.extend([""] * (rows - len(snake)))
    snake.append(powers)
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
    projected = input_weights(truth_table, n)
    weights, table = projected
    reads = _lookup_reads(weights)

    @cache
    def pack() -> str:
        # Precision fallbacks can skip packing entirely.
        return _lookup_cells(table)

    packed = _packed(reads, table, pack=pack)
    if default is None:
        bias = parity_bias(truth_table)
        plain = "0" + reads + "1g68*-n;\n" + table
        default = (
            _default_lookup(projected, plain, packed)
            if bias is None
            else _parity(n, bias)
        )
    root = (2 * len(packed)) ** 0.5
    candidates = [default]
    candidates.extend(
        _packed_folded(reads, table, max(4, round(root * scale)), pack=pack)
        for scale in (0.9, 1.0, 1.1, 1.2)
    )
    return min(candidates, key=balance_score)


def fish_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_fish(request.table)
    return fish(request.table, request.width)
