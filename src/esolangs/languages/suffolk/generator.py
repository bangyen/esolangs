"""Suffolk Boolean program generator: a countdown sweep or a walk.

Returns the shortest program over the essential inputs.  One sweep adds the
inputs up at the weights of a binary row, or of a signed sum the table is a
function of (:func:`_counted`), and counts the table's steps up and down below
that index.  One takes four quarters of the rows at once (:func:`quarter_sweep`).
Where few states read the inputs one at a time, a pass an input walks them
(:mod:`.walk`): n=12 two adjacent ones 460 chars (2026-12-26).
Each pass reads one record and prints only when the whole record arrived.

Size:
    O(T).  n=10 and: 427 chars, n=10 majority: 556 chars, n=10 random
    1847: 4,723 chars. A counted sweep over m essential inputs is at most
    61m+310 chars, 5 more a step in its outputs past the first and 2 an
    ignored input. Constants: L=2n+158+3b chars, L+2 commands (L+7 at n=1),
    15+bl(L-1)+bl(n) written bits, b the answer.
"""

import math
from collections.abc import Sequence

from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.suffolk._quarters import COUNTS, FIRST, TOP, hosted, moves
from esolangs.languages.suffolk.walk import walk
from esolangs.runtime._program import Program

#: The cell plan.  Cost here is a cell's *index* -- every read spends one
#: ``>`` per cell crossed -- so the countdown, which every sweep op reads,
#: takes cell 0 and spells that read ``<``.  Cell 1 carries the two the
#: countdown subtracts.
_DOWN, _TWO = 0, 1
#: The quarter sweep's further cells: 2 to 8 count (:mod:`._quarters`), 9 and 10
#: hold the first two inputs, and 11 flags a complete record.  Cells 1 and 2 hold
#: the rest of the row in two parts until the sweep needs them.
_RAW, _COLUMN, _CHECK = range(FIRST + len(COUNTS), FIRST + len(COUNTS) + 3)
_HIGH, _LOW = 1, 2


def _write(cell: int) -> str:
    """``cell <- max(0, cell + 1 - acc)``, clearing pointer and accumulator."""
    return ">" * cell + "!"


def _read(cell: int) -> str:
    """Sum ``cell`` into the accumulator."""
    return ">" * cell + "<"


def _one(cell: int) -> str:
    """Set a cell to one whatever it held: reading it cancels the old value."""
    return _read(cell) + _write(cell)


def _set(cell: int, value: int) -> str:
    """Set a cell to a positive constant and clear the accumulator."""
    return _one(cell) + _write(cell) * (value - 1)


def _read_byte(cell: int, *, check_at: int | None = None, used: bool = True) -> str:
    """Read an input, recording EOF on the last byte."""
    code = ">" * cell + ",!"
    if check_at is None:
        return code
    if not used:
        # A discarded bit need not touch its original scratch cell, which
        # the caller resets before reusing. Test it against a cleared cell.
        clear = _one(check_at) + _read(check_at) * 2 + _write(check_at)
        return clear + ">" * check_at + ",!"
    # The destination started at 48, so it holds 0/1 for an ASCII bit and
    # 49 on EOF. Clamp 2 minus that value and negate the valid flag.
    tmp = check_at + 1
    return code + _one(tmp) + _read(cell) + _write(tmp) + _nor(check_at, tmp)


def _checked_output(check_at: int, mask_cell: int, *parts: tuple[int, int]) -> str:
    """Print the parts' sum minus one, suppressing output on an incomplete row."""
    one = check_at + 1
    # Each write keeps its old value on a valid row (subtracting one),
    # or clears it on EOF (subtracting one plus its maximum value).
    # The flag is read fifty times. Copy it to the spent low scratch cell
    # so the output tail does not have to cross the whole circuit for each.
    copy = _nor(one, check_at) + _nor(mask_cell, one) + _one(one)
    mask = [
        _read(one) + _read(mask_cell) * maximum + _write(cell)
        for cell, maximum in parts
    ]
    return copy + "".join(mask) + "".join(_read(cell) for cell, _ in parts) + "."


def suffolk(truth_table: str) -> str:
    """Return the shortest of the countdown sweeps and the walk."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(n, int(bit))
    projected = input_weights(truth_table, n)
    others = [quarter_sweep(projected), walk(truth_table, n)]
    built = [code for code in others if code is not None]
    least = min(map(len, built), default=math.inf)
    # A sweep takes four characters a round and four a step, the first round
    # apart: one that cannot win is not drawn, T characters each of up to five.
    counted = [
        _counted(table, weights)
        for weights, table in (projected, *signed_lookups(projected))
        if 4 * (len(table) + table.count("01") + table.count("10") - 1) <= least
    ]
    return min((*counted, *built), key=len)


def _constant(n: int, bit: int) -> str:
    """Read ``n`` inputs and print ``bit``."""
    # Reset the flag before the last read so its write gives zero on
    # an ASCII bit and one on EOF, even after a partial prefix.
    flag = _one(0) + _read(0) * 2 + _write(0)
    reads = "!" + ",!" * (n - 1) + flag + ",!"
    answer = _ASCII_ZERO + 1 + bit
    return reads + _set(1, answer - 1) + "<" * answer + _write(1) + _read(1) + "."


#: The counted sweep's step counters and first sum, after cells 0 and 1.
_FALLS, _RISES, _SUM = 2, 3, 4


def _counted(outputs: str, weights: Sequence[int]) -> str:
    """Sweep the outputs by a count a weight instead of the rows.

    Each essential byte becomes its negated bit in cell 0, and one read of
    it into its weight's sum cell, which starts at one, adds the bit, or its
    negation where the weight is negative.
    """
    sums, flag = _sum_cells(weights)
    out = [_write(_DOWN), *map(_one, sums.values())]
    out += _add_inputs(weights, sums, flag)
    out.append(_sweep(outputs, sums))
    out.append(_write(_TWO) * (_ASCII_ZERO - 2))
    return "".join(out) + _checked_output(flag, _DOWN, (_TWO, _ASCII_ZERO), (_FALLS, 2))


def _sum_cells(weights: Sequence[int]) -> tuple[dict[int, int], int]:
    """Return each weight's sum cell and the cell after them."""
    # The heaviest sum sits lowest, its reads being the most.
    sizes = sorted({*map(abs, weights)} - {0}, reverse=True)
    return {size: _SUM + k for k, size in enumerate(sizes)}, _SUM + len(sizes)


def _add_inputs(weights: Sequence[int], sums: dict[int, int], flag: int) -> list[str]:
    """Read an input a weight into the sums, the last checked at ``flag``."""
    out = []
    for i, weight in enumerate(weights):
        check = flag if i == len(weights) - 1 else None
        if not weight:
            out.append(_read_byte(_DOWN, check_at=check, used=False))
            continue
        out.append(_set(_DOWN, _ASCII_ZERO) + _read_byte(_DOWN, check_at=check))
        if weight < 0:
            out.append(_nor(_DOWN, _DOWN))
        out.append(_read(_DOWN) + _write(sums[abs(weight)]))
    return out


def _sweep(outputs: str, sums: dict[int, int]) -> str:
    """Leave the output at the sums' index, plus one, in the falling count.

    Cell 0 counts down from the outputs left past the index, each sum read its
    weight over: it reads zero on exactly the last ``index`` rounds, which
    turns ``count <- max(0, count + 1 - cell0)`` into "add one if the entry is
    below the index".  Counting the entries where the table steps up and where
    it steps down telescopes to the output there.
    """
    rounds = len(outputs)
    out = [_one(_DOWN) + _write(_DOWN) * (rounds + sum(sums) - 2)]
    out += (_read(cell) * weight for weight, cell in sums.items())
    out.append(_write(_DOWN))
    out.append(_one(_TWO) + _write(_TWO))
    out.extend(_nor(cell, _TWO) for cell in (_FALLS, _RISES))
    for row in reversed(range(rounds)):
        if row < rounds - 1:
            out.append(_read(_TWO) + _write(_DOWN))
        rise = int(outputs[row]) - int(outputs[row + 1 : row + 2] or 0)
        if rise:
            out.append(_read(_DOWN) + _write(_RISES if rise > 0 else _FALLS))
    if outputs[0] == "1":
        out.append(_write(_FALLS))
    out.append(_read(_RISES) + _write(_FALLS))  # falls <- f(count) + 1
    return "".join(out)


def _load_countdown(n: int, used: list[int], rounds: int) -> str:
    """Read a record: cell 0 <- ``rounds - x``, and the two top bits.

    Only ``!`` raises a cell, by one, so the countdown costs ``rounds`` writes;
    everything subtracted from it is reads.  Each byte becomes its negated bit
    in cell 0, where a read is one character, and is summed at once into the
    cell holding the row's high or low half.  Splitting the row makes the
    weights Theta(sqrt(T)) instead of Theta(T) ([ablations.split_row_sums]).
    """
    top, _, *rest = used
    lower = len(rest)
    high = min(lower, lower // 2 + 1)
    out = [_write(_DOWN)]  # Clear the accumulator left by a previous print.
    sums = {}
    offset = 0
    for cell, inputs in (
        (_HIGH, rest[:high]),
        (_LOW, rest[high:]),
    ):
        if not inputs:
            continue
        # Each input adds one and subtracts its weight if clear, so starting
        # at 2**size - 1 - size ends at the sum.  A lone input would start at
        # zero, which takes longer to write than the one it starts at.
        size = len(inputs)
        out.append(_set(cell, max(1, (1 << size) - 1 - size)))
        unit = rounds >> high if cell == _HIGH else 1
        offset += unit * (size == 1)
        sums.update({i: (cell, 1 << size - 1 - j) for j, i in enumerate(inputs)})

    for i in range(n):
        check = _CHECK if i == n - 1 else None
        if i not in used:
            out.append(_read_byte(_DOWN, check_at=check, used=False))
            continue
        out.append(_set(_DOWN, _ASCII_ZERO) + _read_byte(_DOWN, check_at=check))
        if i in sums:
            cell, weight = sums[i]
            out.append(_read(_DOWN) * weight + _write(cell))
        # The top bits steer the columns instead of the countdown.
        elif i == top:
            out.append(_nor(_RAW, _DOWN))
        else:
            out.append(_nor(_COLUMN, _DOWN))

    out.append(_one(_DOWN))
    out.append(_write(_DOWN) * (rounds - 2 + offset))
    out.append(_read(_HIGH) * (rounds >> high))
    out.append((_read(_LOW) if lower > high else "") + _write(_DOWN))
    out.append(_one(_TWO) + _write(_TWO))  # cell 1 <- 2
    # Stale counters and the low sum cancel against themselves.
    out.extend(_nor(cell, _TWO) for cell in range(_TWO + 1, _RAW))
    return "".join(out)


def quarter_sweep(projected: WeightedLookup) -> str | None:
    """Sweep a quarter of the rows, two columns to each of two levels.

    None below four essential inputs.  Cell 0 admits exactly the counts between
    rows up to the one read, as in :func:`_sweep`, so they give that row's levels.
    """
    weights, table = projected
    used = [i for i, weight in enumerate(weights) if weight]
    if len(used) < 4:
        return None
    rounds = len(table) // 4
    out = [_load_countdown(len(weights), used, rounds)]
    step = _read(_TWO) + _write(_DOWN)
    start, *later = moves(table)
    for counts, early in reversed(hosted(later)):
        out.append(step)
        for cell, (count, free) in enumerate(zip(counts, early, strict=True), FIRST):
            out.append(_write(cell) * free + (_read(_DOWN) + _write(cell)) * count)
    out += [_write(FIRST + i) * count for i, count in enumerate(start)]

    # Cell ``down`` <- TOP + 1 - second level, then ``both`` <- first level + 1.
    down, both = FIRST, FIRST + 1
    first, second = zip(*COUNTS, strict=True)
    out.append(_write(down) * TOP + _weigh(second) + _write(down))
    out.append(_weigh([-by for by in first]) + _write(both))
    # Keep TOP + 2 - level for the level the top input picks, else zero.  Cell 0
    # holds the input's negation, then the input.
    out.append(_nor(_DOWN, _RAW) + _write(_TWO) * TOP)
    out.append(_read(both) + _read(_DOWN) * (TOP + 2) + _write(_TWO))
    out.append(_nor(_DOWN, _DOWN) + _read(_DOWN) * (TOP + 2) + _write(down))
    # Cell 0 <- t + 1 for t = level - column, then less eight, then four.
    out.append(_set(_DOWN, TOP + 2) + _read(_TWO) + _read(down) + _read(_COLUMN))
    out.append(_write(_DOWN))
    for least, fold in ((8, 8), (5, 4)):
        out.append(_set(both, least - 1) + _read(_DOWN) + _write(both))
        out.append(_nor(down, both) + _read(down) * fold + _write(_DOWN))
    # Each fold added one: the answer is whether four or more is left.
    out.append(_set(both, 3) + _read(_DOWN) + _write(both) + _nor(down, both))
    out.append(_write(down) + _set(_TWO, _ASCII_ZERO))
    return "".join(out) + _checked_output(_CHECK, _DOWN, (_TWO, _ASCII_ZERO), (down, 2))


def _weigh(counts: Sequence[int]) -> str:
    """Read each counter its positive weight over."""
    return "".join(_read(FIRST + i) * max(0, by) for i, by in enumerate(counts))


def _nor(target: int, operand: int) -> str:
    """Write a bit's negation, cancelling the target's previous value."""
    return _read(target) + _read(operand) + _write(target)


def suffolk_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return suffolk(request.table)
