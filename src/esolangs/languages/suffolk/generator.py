"""Suffolk Boolean program generator: shared NOR cofactors or a countdown sweep.

Returns the shortest program over the essential inputs: a mux DAG of
NOR gates sharing equal cofactors (admitted only when it fits the workspace
ledger), a countdown sweep that counts the table's steps up and down, and from eight
inputs one over a quarter of the rows (:func:`quarter_sweep`).
A table symmetric in its essential inputs races the sweep over its outputs by
one-count (:func:`_counted`), ``m + 1`` rounds.  Inputs the table cannot tell
apart otherwise share a sum cell, read its weight over, for a round a count a
class ([ablations.class_weights]).  A negative weight's bit is turned over
before it is added.  Where the leading inputs leave only two tables, a first
sweep finds which, a bit in the second's sums.
A rest that splits again takes another.
Where few states read the inputs one at a time, a pass an input walks them
(:mod:`.walk`): n=12 two adjacent ones 4,911 -> 460 chars, or
with two numbers' halves in step, a shared bit 5,230 -> 686.
Each pass reads one record and prints only when the whole record arrived.

Size:
    DAG route O(T) (nodes limited to O(n), rendering O(n**2)); sweep route
    O(T).  n=10 and: 427 chars, n=10 majority: 556 chars, n=10 random
    1847: 4,934 chars. A counted sweep over m essential inputs is at most
    61m+310 chars, 5 more a step in its outputs past the first and 2 an
    ignored input. Constants: L=2n+158+3b chars, L+2 commands (L+7 at n=1),
    15+bl(L-1)+bl(n) written bits, b the answer.
"""

from collections.abc import Sequence
from typing import NamedTuple

from esolangs.generation.helpers import (
    _ASCII_ONE,
    _ASCII_ZERO,
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.suffolk._quarters import FIRST, TOP, moves
from esolangs.languages.suffolk.walk import walk
from esolangs.runtime._program import Program

#: The cell plan.  Cost here is a cell's *index* -- every read spends one
#: ``>`` per cell crossed -- so the countdown, which every sweep op reads,
#: takes cell 0 and spells that read ``<``.  Cell 1 carries the two the
#: countdown subtracts, 2-5
#: count each half-table's falling and rising steps, and 6-7 hold the top
#: bit that picks between the halves.
_DOWN, _TWO = 0, 1
_COUNTS = ((2, 3), (4, 5))
_RAW, _NEGATED = 6, 7
#: Cells 1 and 2 hold the row's high and low halves until the sweep needs them,
#: and cell 8 flags a complete record.
_HIGH, _LOW, _CHECK = 1, 2, 8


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


#: The cells each leading input fills.
type _Tops = tuple[tuple[int, ...], ...]
type _Projection = tuple[list[int], str]


def _project(table: str, inputs: int) -> _Projection:
    used = essential_inputs(table, inputs)
    reduced = read_at(table, used, inputs) if 0 < len(used) < inputs else table
    return used, reduced


def suffolk(truth_table: str) -> str:
    """Return the smallest of the countdown-sweep and shared-NOR-DAG programs.

    The DAG route is only admitted when it fits the workspace ledger;
    otherwise -- or when it is longer -- the countdown sweep wins.
    """
    n = _validate_truth_table(truth_table)
    projection = _project(truth_table, n)
    lookup = _lookup(truth_table, n, projection=projection)
    used, reduced = projection
    if len(used) >= 8:
        lookup = min(lookup, quarter_sweep(reduced, n, used), key=len)
    shared = shared_dag(truth_table, n, projection=projection)
    best = lookup if shared is None or len(shared) >= len(lookup) else shared
    weighted = input_weights(truth_table, n)
    # A lone essential input is its own count.
    counted = weighted if len(used) == 1 else counted_lookup(weighted)
    if counted is not None:
        best = min(best, _counted(counted.table, counted.weights), key=len)
    for signed in signed_lookups(weighted):
        best = min(best, _counted(signed.table, signed.weights), key=len)
    for chain in chained_lookups(weighted, _sweep_length):
        best = min(best, _split(chain), key=len)
    walked = walk(truth_table, n)
    return best if walked is None or len(best) <= len(walked) else walked


def _sweep_length(lookup: WeightedLookup) -> int:
    """Price an index by the sweep that reads it."""
    return len(_sweep(lookup.table, _sum_cells(lookup.weights)[0]))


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


def _split(splits: Sequence[SplitLookup]) -> str:
    """Sweep for the leading inputs' bit, then with it among the later inputs.

    A sweep leaves the bit plus one in the falling count, whose clamped
    negation joins the next one's sums as an input's would
    (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    sums, _ = _sum_cells(splits[0].first.weights)
    out = [_write(_DOWN), *map(_one, sums.values())]
    lead = 0
    for (first, outputs), state, (weights, _) in splits:
        start, lead = lead, max(i for i, weight in enumerate(first) if weight) + 1
        out += _add_inputs(first[start:lead], sums, None)
        out.append(_sweep(outputs, sums))
        # A write adds one: 1 + 1 - (bit + 1).
        out.append(_one(_DOWN) + _read(_FALLS) + _write(_DOWN))
        sums, flag = _sum_cells([state, *weights])
        out += map(_one, sums.values())
        if state < 0:
            out.append(_nor(_DOWN, _DOWN))
        out.append(_read(_DOWN) + _write(sums[abs(state)]))
    out += _add_inputs(weights[lead:], sums, flag)
    out.append(_sweep(splits[-1].second.table, sums))
    out.append(_write(_TWO) * (_ASCII_ZERO - 2))
    return "".join(out) + _checked_output(flag, _DOWN, (_TWO, _ASCII_ZERO), (_FALLS, 2))


def _sum_cells(weights: Sequence[int]) -> tuple[dict[int, int], int]:
    """Return each weight's sum cell and the cell after them."""
    # The heaviest sum sits lowest, its reads being the most.
    sizes = sorted({*map(abs, weights)} - {0}, reverse=True)
    return {size: _SUM + k for k, size in enumerate(sizes)}, _SUM + len(sizes)


def _add_inputs(
    weights: Sequence[int], sums: dict[int, int], flag: int | None
) -> list[str]:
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
    weight over, and the sweep is :func:`_lookup`'s with no top bit: the
    counted steps telescope to the output at the index.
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


def _load_countdown(
    n: int, used: list[int], rounds: int, tops: _Tops, check_at: int
) -> str:
    """Read a record: cell 0 <- ``rounds - x``, and the top bits.

    Each top bit fills its cells with itself, its negation and so on.
    Only ``!`` raises a cell, by one, so the countdown costs ``rounds`` writes;
    everything subtracted from it is reads.  Each byte becomes its negated bit
    in cell 0, where a read is one character, and is summed at once into the
    cell holding the row's high or low half.  Splitting the row makes the
    weights Theta(sqrt(T)) instead of Theta(T) ([ablations.split_row_sums]).
    """
    lower = len(used) - len(tops)
    high = min(lower, lower // 2 + 1)
    out = [_write(_DOWN)]  # Clear the accumulator left by a previous print.
    sums = {}
    offset = 0
    for cell, inputs in (
        (_HIGH, used[len(tops) :][:high]),
        (_LOW, used[len(tops) + high :]),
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
        check = check_at if i == n - 1 else None
        if i not in used:
            out.append(_read_byte(_DOWN, check_at=check, used=False))
            continue
        out.append(_set(_DOWN, _ASCII_ZERO) + _read_byte(_DOWN, check_at=check))
        if i in sums:
            cell, weight = sums[i]
            out.append(_read(_DOWN) * weight + _write(cell))
        else:
            # The top bits steer the columns instead of the countdown.
            source = _DOWN
            for cell in tops[used.index(i)]:
                out.append(_nor(cell, source))
                source = cell

    out.append(_one(_DOWN))
    if lower:
        out.append(_write(_DOWN) * (rounds - 2 + offset))
        out.append(_read(_HIGH) * (rounds >> high))
        out.append((_read(_LOW) if lower > high else "") + _write(_DOWN))
    out.append(_one(_TWO) + _write(_TWO))  # cell 1 <- 2
    # Stale counters and the low sum cancel against themselves.
    out.extend(_nor(cell, _TWO) for cell in range(_TWO + 1, tops[0][0]))
    return "".join(out)


def _lookup(truth_table: str, n: int, *, projection: _Projection | None = None) -> str:
    """Render one countdown sweep for a validated truth table.

    ``!`` is the only write and computes ``max(0, cell + 1 - acc)``, a
    clamped subtraction.  This candidate counts table steps.  Cell 0 counts
    down from ``H - x``, so it reads zero on exactly the last ``x`` of the
    sweep's ``H`` rounds, turning ``count <- max(0, count + 1 - cell0)``
    into "add one if the row is below ``x``".  Counting the rows where the
    table steps up and where it steps down telescopes to ``f(x)``, since
    between two steps the table is constant.  The top input splits the table
    in half and each half gets its own pair of counters, halving the sweep.
    """
    if (constant := constant_output(truth_table)) is not None:
        # Reset the flag before the last read so its write gives zero on
        # an ASCII bit and one on EOF, even after a partial prefix.
        flag = _one(0) + _read(0) * 2 + _write(0)
        reads = "!" + ",!" * (n - 1) + flag + ",!"
        answer = _ASCII_ONE + int(constant)
        return reads + _set(1, answer - 1) + "<" * answer + _write(1) + _read(1) + "."

    used, reduced = projection if projection is not None else _project(truth_table, n)
    half = len(reduced) // 2
    halves = (reduced[:half], reduced[half:])
    # Each half's (falling, rising) step counters, in table order.
    (falls0, rises0), (falls1, rises1) = _COUNTS

    out = [_load_countdown(n, used, half, ((_RAW, _NEGATED),), _CHECK)]

    step = _read(_TWO) + _write(_DOWN)
    for round_ in range(half):
        if round_:
            out.append(step)
        row = half - 1 - round_
        for table, (falls, rises) in zip(halves, _COUNTS, strict=True):
            # The row the sweep just left (one higher); past the top it is 0.
            previous = int(table[row + 1]) if row + 1 < half else 0
            rise = int(table[row]) - previous
            if rise:
                out.append(_read(_DOWN) + _write(rises if rise > 0 else falls))

    for table, (falls, rises) in zip(halves, _COUNTS, strict=True):
        if table[0] == "1":
            out.append(_write(falls))  # f(0) rides on the falling count
        out.append(_read(rises) + _write(falls))  # falls <- f(x) + 1
    # Each half answers max(0, 2 - (f + 1) - 2 * bit), which is the other
    # half's answer or zero, so their sum is the complement of the one the
    # top bit selects and one more clamp turns it back into f + 1.
    out.append(_one(rises0) + _read(falls0))
    out.append(_read(_RAW) * 2 + _write(rises0))
    out.append(_one(rises1) + _read(falls1))
    out.append(_read(_NEGATED) * 2 + _write(rises1))
    out.append(_one(falls0) + _read(rises0) + _read(rises1))
    out.append(_write(falls0) + _write(_TWO) * (_ASCII_ZERO - 2))
    return "".join(out) + _checked_output(
        _CHECK, _DOWN, (_TWO, _ASCII_ZERO), (falls0, 2)
    )


def quarter_sweep(table: str, n: int, used: list[int]) -> str:
    """Sweep a quarter of the rows, two columns to each of two levels.

    Needs four used inputs.  Cell 0 admits exactly the events between rows up to
    the one read, as in :func:`_lookup`, so the counts give that row's levels.
    """
    raw, negated, column, check = 7, 8, 9, 10
    both, down, one, two, cross = range(FIRST, raw)
    rounds = len(table) // 4
    out = [_load_countdown(n, used, rounds, ((raw, negated), (column,)), check)]
    step = _read(_TWO) + _write(_DOWN)
    event = [_read(_DOWN) + _write(cell) for cell in range(FIRST, raw)]
    start, *later = moves(table)
    for counts in reversed(later):
        out.append(step)
        out += [text * count for text, count in zip(event, counts, strict=True)]
    out += [_write(FIRST + i) * count for i, count in enumerate(start)]

    # Cell ``down`` <- TOP + 1 - second level, cell ``both`` <- first level + 1.
    out.append(_write(down) * TOP + _read(both) + _read(cross) + _write(down))
    out.append(_read(one) + (_read(two) + _read(cross)) * 2 + _write(both))
    # Keep TOP + 1 - level for the level the top input picks, else zero.
    out.append(_set(one, TOP + 1) + _read(both) + _read(raw) * (TOP + 1) + _write(one))
    out.append(_read(raw) + _read(negated) * (TOP + 2) + _write(down))
    # Cell 0 <- t + 1 for t = level - column, then less four from four up.
    out.append(_set(_DOWN, TOP + 1) + _read(one) + _read(down) + _read(column))
    out.append(_write(_DOWN))
    out.append(_set(both, 3) + _read(_DOWN) + _write(both) + _nor(down, both))
    out.append(_read(down) * 4 + _write(_DOWN))
    # The answer is whether three or more is left.
    out.append(_set(both, 2) + _read(_DOWN) + _write(both) + _nor(down, both))
    out.append(_write(down) + _write(_TWO) * (_ASCII_ZERO - 2))
    return "".join(out) + _checked_output(check, _DOWN, (_TWO, _ASCII_ZERO), (down, 2))


#: The DAG route's cells: 0-2 are scratch, then the shared zero and one
#: cells, then the inputs, then one cell per mux node.
_ZERO_CELL, _ONE_CELL, _FIRST_INPUT_CELL = 3, 4, 5
#: Writes that lift a cleared cell to ASCII ``0`` for the final print.
_ASCII_OFFSET_WRITES = 47


class _Mux(NamedTuple):
    """The mux a distinct cofactor needs, over complemented child cells."""

    depth: int
    zero: int
    one: int
    target: int


def _fits_workspace(count: int, nodes: int, inputs: int) -> bool:
    """Whether the cell and pointer bits fit the lookup's tape cap."""
    # Tape cells are binary except the shared byte/ASCII-offset cell
    # (six bits). The accumulator also needs six bits.
    # Pay any pointer growth above the lookup's three bits from its tape cap.
    tape_bits = 10 + count + nodes
    pointer_bits = (4 + count + nodes).bit_length()
    return tape_bits + pointer_bits <= max(19, 4 * inputs - 1) + 3


def _nor(target: int, *operands: int) -> str:
    """Write NOR of Boolean operands, cancelling the target's previous value."""
    return _read(target) + "".join(_read(cell) for cell in operands) + _write(target)


def shared_dag(
    table: str, inputs: int, *, projection: _Projection | None = None
) -> str | None:
    """Return a reduced cofactor circuit within the existing workspace ledger."""
    used, reduced = projection if projection is not None else _project(table, inputs)
    if not used:
        return None
    ids = subtree_ids(reduced)
    count = len(used)
    # Store complemented cofactors: false/true use the shared one/zero cells.
    slots = {0: _ZERO_CELL, 1: _ONE_CELL}
    nodes: list[_Mux] = []
    for depth in range(count - 1, -1, -1):
        for index, state in enumerate(ids[depth]):
            if state in slots:
                continue
            zero, one = ids[depth + 1][2 * index : 2 * index + 2]
            if zero == one:
                slots[state] = slots[zero]
            else:
                target = _FIRST_INPUT_CELL + count + len(nodes)
                slots[state] = target
                nodes.append(_Mux(depth, slots[zero], slots[one], target))
    if not _fits_workspace(count, len(nodes), inputs):
        return None
    # The ledger limits nodes to O(n): rendering costs O(n²), hence O(T).
    # Initial ! clears the previous print's accumulator on a repeated pass.
    out = [_write(0), _one(_ZERO_CELL)]
    positions = {original: i for i, original in enumerate(used)}
    check_at = _FIRST_INPUT_CELL + count + len(nodes)
    for original in range(inputs):
        check = check_at if original == inputs - 1 else None
        position = positions.get(original)
        if position is None:
            out.append(_read_byte(0, check_at=check, used=False))
        else:
            out.append(
                _one(0)
                + _write(0) * _ASCII_OFFSET_WRITES
                + _read_byte(0, check_at=check)
            )
            out.append(_nor(1, 0) + _nor(_FIRST_INPUT_CELL + position, 1))
    for depth, zero, one, target in nodes:
        # For complemented children g0/g1, complement of the mux is
        # NOR(NOR(b,g0), NOR(not-b,g1)). Scratch cells are reused per node.
        out.append(
            _nor(0, _FIRST_INPUT_CELL + depth)
            + _nor(1, 0, zero)
            + _nor(2, _FIRST_INPUT_CELL + depth, one)
            + _nor(target, 1, 2)
        )
    out.append(
        _nor(1, slots[ids[0][0]])
        + _one(0)
        + _write(0) * _ASCII_OFFSET_WRITES
        + _checked_output(check_at, 2, (0, _ASCII_ZERO), (_ZERO_CELL, 1), (1, 1))
    )
    return "".join(out)


def suffolk_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return suffolk(request.table)
