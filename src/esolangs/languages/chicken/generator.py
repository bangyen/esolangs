"""Chicken Boolean program generator: the table is the program's own lines.

The answer is a line count read back out of the code region.  The rows sit
after the program as one line each, ``chicken`` for the chosen stored value and a
blank line for the other, so a row is a cell holding 1 or 0.  The program
reads each essential input as ``input[p] == true`` (``"1"`` loosely equals
true; ``"0"`` and a missing character do not), folds the bits into a row
number by Horner's rule starting from a pushed base, and loads that cell.  The
base is the first multiple of ``2**(m-1)`` past the program, with blank lines
filling the gap, so no address constant grows with the program.  A table that
is mostly 1 stores its zeros as lines and subtracts the loaded cell from a 1
pushed first.  While a leading input has a constant side, its test jumps
over an exit pushing that side's bit, and only the rest's rows are stored,
when that is shorter.  A constant quarter under the next two inputs exits
the same way through both tests, and those inputs index the other three
quarters read as matching its sides, so it indexes last and is not stored.

A run of consecutive inputs read unnegated may instead be read by one loop
(:func:`_loop`), its counter stored in the program's spent first line.  It
costs a fixed 1,933+8n characters against about 300 a position unrolled,
but aligns the base to ``2**m`` rather than ``2**(m-1)``; the shorter
program ships ([ablations.input_loop_20261217]).

Where few weighted sums of the inputs decide the table, the rows are the
answers by that sum (:func:`_summed`).  The weights count the ones of each
class of inputs the table cannot tell apart, ``m + 1`` rows when symmetric, or
are the least that serve, above 0 or of either sign; a negative one subtracts
its bit.  Inputs are read from the largest weight down, multiplying the sum so
far or a group's own (:func:`_reads`).  The base is also pushed as a product,
by a factor near what the multipliers leave of its square root
([ablations.class_counts], [ablations.signed_weights]).
Where the leading inputs leave only two tables, the program looks up which
and indexes a second table with that bit first, and so on down a chain
(:func:`_split`; three random 5-input tables xored: 12,268 -> 7,737 chars).
A table that at most 127 states answer races one loop moving the state
through a table it jumps over (:func:`_walked`; two adjacent ones at n=12:
12,932 -> 2,809 chars).

Size:
    O(T+n^2) characters for m essential inputs and T=2**m rows: eight per
    stored one-line, one per blank, plus fewer than T/2 alignment lines
    unrolled or T looped.  n=4 parity: 1,406 chars; n=8 parity: 2,102
    chars; n=12 a < b: 4,954 chars; n=16 zero half: 170,352 chars against
    219,408 unfolded; n=16 zero quarter: 261,748 against 276,955.
    Constants: 1/24 chars, 1/2 commands and
    8n+5/8n+9 written bits for zero/one, including the halt latch.

Decisions:
    * Rows are the cheaper of the two polarities, inverted only past the 112
      characters the inversion costs (see [ablations.polarity]).
"""

from collections.abc import Sequence
from functools import cache
from itertools import product
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    read_at,
    signed_sum,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Opcodes, as chickens a line.
_CHICKEN, _ADD, _SUB, _MUL, _CMP, _LOAD = 1, 2, 3, 4, 5, 6
_PUSH = 10
_JUMP = 8
#: Ones past the zeros that repay what inversion adds ([ablations.polarity]).
_INVERT_MARGIN = 16


def _line(count: int) -> str:
    return " ".join(["chicken"] * count) + "\n"


def _push(value: int) -> str:
    return _line(_PUSH + value)


def _bit(position: int) -> list[str]:
    """Push ``input[position] == true``: ``"1"`` loosely equals true."""
    return [
        _push(position),
        _line(_LOAD),
        _line(1),
        _line(_CHICKEN),
        _line(_CHICKEN),
        _line(_CMP),
        _line(_CMP),
    ]


def _folded(truth_table: str, n: int, *, quarter: bool = False) -> str | None:
    """Answer each leading input's constant side first, then index the rest.

    While one half of the span is constant, its input's test jumps over a
    two-line exit pushing that half's bit when the input takes the other
    side (``== 0`` negates a test whose one side is constant).  The rest's
    rows follow as in :func:`_program`, so a constant half stores no rows.
    ``quarter`` then exits a constant quarter of the rest (:func:`_quarter`).
    None when there is nothing to fold.
    """
    constant = constant_span_test(truth_table)
    start, stop, depth = 0, len(truth_table), 0
    prefix: list[str] = []
    while not constant(start, stop):
        mid = (start + stop) // 2
        if constant(start, mid):
            test, bit, start = _bit(depth), truth_table[start], mid
        elif constant(mid, stop):
            test, bit, stop = (
                [*_bit(depth), _push(0), _line(_CMP)],
                truth_table[mid],
                mid,
            )
        else:
            break
        prefix += [*test, _push(2), _line(_JUMP), _push(int(bit)), "\n"]
        depth += 1
    rest = truth_table[start:stop]
    if quarter:
        found = _quarter(rest, n - depth, depth)
        if found is None:
            return None
        exit_, rows, positions, flips = found
        return _program(rows, positions, [*prefix, *exit_], flips)
    if not prefix:
        return None
    if constant(start, stop):
        return "".join([*prefix, _push(int(rest[0])), "\n"])
    essential = essential_inputs(rest, n - depth)
    rows = read_at(rest, essential, n - depth)
    return _program(rows, [depth + k for k in essential], prefix)


def _away(position: int, side: int) -> list[str]:
    """Push whether input ``position`` is not ``side``."""
    return _bit(position) if side == 0 else [*_bit(position), _push(0), _line(_CMP)]


def _quarter(
    span: str, m: int, depth: int
) -> tuple[list[str], str, list[int], set[int]] | None:
    """Exit a constant quarter of ``span`` under inputs ``depth``, ``depth + 1``.

    Returns the exit, the other quarters' rows, their positions and the
    positions read negated.  Each of the two inputs is read as whether it
    matches the constant quarter's side, so that quarter indexes last and
    is not stored.  None when ``span`` has no constant quarter.
    """
    constant = constant_span_test(span)
    size = len(span) // 4
    found = [q for q in range(4) if size and constant(q * size, (q + 1) * size)]
    if not found:
        return None
    s, t = divmod(found[0], 2)
    inner = [*_away(depth + 1, t), _push(2), _line(_JUMP)]
    inner += [_push(int(span[found[0] * size])), "\n"]
    exit_ = [*_away(depth, s), _push(len(inner)), _line(_JUMP), *inner]
    order = sorted(range(4), key=lambda q: (q >> 1 == s, q & 1 == t))
    quarters = [span[q * size : (q + 1) * size] for q in order]
    # The last quarter repeats the first, so it adds no essential input.
    filled = "".join([*quarters[:3], quarters[0]])
    essential = [0, 1, *(e for e in essential_inputs(filled, m) if e >= 2)]
    rows = read_at(filled, essential, m)
    flips = {depth + i for i, side in enumerate((s, t)) if side == 0}
    return exit_, rows[: 3 * len(rows) // 4], [depth + e for e in essential], flips


def _program(
    rows: str,
    positions: list[int],
    prefix: Sequence[str] = (),
    flips: frozenset[int] | set[int] = frozenset(),
    *,
    weights: Sequence[int] | None = None,
    low: int = 0,
) -> str:
    """Return the program reading ``positions`` and answering ``rows[index]``.

    ``rows`` has one character a row; its chosen polarity is stored as
    ``chicken`` lines, inverted only when that repays the extra instructions.
    The index adds ``weights[step]`` for each input that is 1, by default the
    row number's place values, and ``rows`` starts at the least sum, ``low``.
    """
    if weights is None:
        weights = [1 << k for k in reversed(range(len(positions)))]
        double, count = True, False
        bodies = [_reads(positions, weights, flips, weights[0])]
    else:
        double, count = False, set(weights) == {1}
        firsts = {abs(weight) for weight in weights} | {1}
        bodies = [
            _reads(positions, weights, flips, first)
            for first in sorted(firsts)
            if max(map(abs, weights)) % first == 0
        ]
    ones = rows.count("1")
    invert = 2 * ones - len(rows) > _INVERT_MARGIN
    cells = [_push(1)] if invert else []
    tail = [_line(_LOAD), "\n"] + ([_line(_SUB)] if invert else []) + ["\n"]
    stored = "1" if not invert else "0"
    data = [_line(1) if row == stored else "\n" for row in rows]
    # A layout is its body, its setup, what the body multiplies the base by,
    # and whether the base is pushed as a product.
    splits = [False] * (not count) + [True] * (not double)
    layouts: list[tuple[list[str], list[str], int, bool]] = [
        (body, [], grown, split) for body, grown in bodies for split in splits
    ]
    start = positions[0]
    if (
        (count or double)
        and not flips
        and positions == list(range(start, start + len(positions)))
    ):
        looped = _loop(start, start + len(positions), double=double)
        layouts.append((*looped, 1 << len(positions) if double else 1, count))
    programs = []
    for body, setup, grown, split in layouts:
        head = [*prefix, *cells, *setup]
        # Cells before the base: registers, the program, and the pushed base.
        used = 2 + len(head) + 1 + len(body) + len(tail)
        scale: list[str] = []
        factor = grown
        if split:
            # The body multiplies the base too little, so it is pushed as a
            # product, since a push costs a chicken a unit.
            used += 2
            extra = max(1, isqrt(used // grown))
            factor = grown * extra
            scale = [_push(extra), _line(_MUL)]
        base = -((low - used) // factor)
        program = [*head, _push(base), *scale, *body, *tail]
        program.append("\n" * (base * factor + low - used))
        programs.append("".join(program + data))
    return min(programs, key=len)


def _reads(
    positions: Sequence[int],
    weights: Sequence[int],
    flips: frozenset[int] | set[int],
    first: int,
) -> tuple[list[str], int]:
    """Return reads adding each input's weight, and what they multiply the base by.

    Inputs of one size of weight are read together, the largest first.  The
    sum so far is a multiple of a unit, ``first`` to begin with, and is
    multiplied where the unit falls to a divisor; a group whose weight is
    more than the unit is added up on its own and multiplied before it joins.
    """
    groups: dict[int, list[tuple[int, int]]] = {}
    for weight, position in sorted(
        zip(weights, positions, strict=True), key=lambda pair: -abs(pair[0])
    ):
        groups.setdefault(abs(weight), []).append(
            (position, _SUB if weight < 0 else _ADD)
        )
    sizes = list(groups)
    units = {*sizes, 1}

    def times(factor: int) -> list[str]:
        return [_push(factor), _line(_MUL)] if factor > 1 else []

    def bit(position: int) -> list[str]:
        return _away(position, 1) if position in flips else _bit(position)

    def group(size: int, unit: int) -> list[str]:
        reads = groups[size]
        if size == unit:
            return [
                line
                for position, join in reads
                for line in (*bit(position), _line(join))
            ]
        # An added input leads, if there is one; otherwise all are subtracted.
        (head, last), *rest = sorted(reads, key=lambda read: read[1])
        lines = bit(head)
        for position, join in rest:
            lines += [*bit(position), _line(_ADD if join == last else _SUB)]
        return [*lines, *times(size // unit), _line(last)]

    @cache
    def after(at: int, unit: int) -> tuple[str, ...]:
        """Return the shortest lines from group ``at``, with the sum in ``unit``."""
        if at == len(sizes):
            return tuple(times(unit))
        return min(
            (
                (*times(unit // new), *group(sizes[at], new), *after(at + 1, new))
                for new in sorted(units, reverse=True)
                if unit % new == 0 and sizes[at] % new == 0
            ),
            key=lambda lines: sum(map(len, lines)),
        )

    return list(after(0, first)), first


def _summed(rows: str, essential: list[int]) -> list[str]:
    """Index by a weighted sum of the inputs, where few sums decide the table.

    The weights count a class of interchangeable inputs, or are the least,
    above 0 or of either sign.
    """
    lookups = [
        (lookup.weights, 0, lookup.table)
        for lookup in counted_lookups(WeightedLookup((1,) * len(essential), rows))
    ]
    if (signed := signed_sum(rows, len(essential))) is not None:
        lookups.append(signed)
    return [
        _program(outputs, essential, weights=weights, low=low)
        for weights, low, outputs in lookups
    ]


def _loop(start: int, stop: int, *, double: bool = True) -> tuple[list[str], list[str]]:
    """Return a loop reading inputs ``start`` to ``stop - 1`` and its setup.

    Cell 2, the program's first line, has run by the time the setup stores
    the counter there; each trip doubles the row (unless it counts), adds
    ``input[i] == true`` and jumps back while the bumped counter is short
    of ``stop``.
    """
    counter = [_push(2), _line(_LOAD), "\n"]
    body = [
        *([_push(2), _line(_MUL)] if double else []),
        *counter,
        _line(_LOAD),
        _line(1),
        _line(_CHICKEN),
        _line(_CHICKEN),
        _line(_CMP),
        _line(_CMP),
        _line(_ADD),
        *counter,
        _push(1),
        _line(_ADD),
        _push(2),
        _line(7),
        *counter,
        _push(stop),
        _line(_SUB),
    ]
    back = len(body) + 4
    body += [_push(0), _push(back), _line(_SUB), _line(_JUMP)]
    return body, [_push(start), _push(2), _line(7)]


def _split(truth_table: str, n: int) -> list[str]:
    """Return the programs that look up a bit, then read it as an input.

    The bit is left on the stack, so a pushed table address added to it is
    where the next read's Horner starts.  Its rows follow the bit's.
    """
    programs = []
    swap = str.maketrans("01", "10")
    for tables in split_chains(truth_table, n):
        for flips in product((False, True), repeat=len(tables) - 1):
            chain = list(tables)
            for at, flip in enumerate(flips):
                if flip:
                    # A complemented bit indexes the other half of the next.
                    chain[at] = chain[at].translate(swap)
                    half = len(chain[at + 1]) // 2
                    chain[at + 1] = chain[at + 1][half:] + chain[at + 1][:half]
            programs.append(_chained(chain))
    return programs


def _chained(tables: Sequence[str]) -> str:
    """Return the program looking up the first of ``tables``, then each by it."""
    bits, *later = tables
    m = len(bits).bit_length() - 1
    first = essential_inputs(bits, m)
    found = read_at(bits, first, m)
    high, _ = _reads(
        first, [1 << k for k in reversed(range(len(first)))], set(), len(found) // 2
    )
    stages = []
    for table in later:
        width = len(table).bit_length() - 1
        used = essential_inputs(table, width)
        assert used[0] == 0
        rows = read_at(table, used, width)
        low, _ = _reads(
            [m + e - 1 for e in used[1:]],
            [1 << k for k in reversed(range(len(used) - 1))],
            set(),
            len(rows) // 2,
        )
        stages.append((rows, low))
        m += width - 1
    last = stages[-1][0]
    invert = 2 * last.count("1") - len(last) > _INVERT_MARGIN
    cells = [_push(1)] if invert else []
    tail = [_line(_LOAD), "\n"] + ([_line(_SUB)] if invert else []) + ["\n"]
    load = [_line(_LOAD), "\n"]
    # Cells before the first rows: two registers and every line, the pushed
    # base and addresses among them.
    count = 2 + len(cells) + 1 + len(high) + len(tail)
    count += sum(len(load) + 2 + len(low) for _, low in stages)
    base = -(-count // (len(found) // 2))
    start = base * (len(found) // 2)
    reads = [*cells, _push(base), *high]
    data = ["\n" * (start - count)]
    data += [_line(1) if row == "1" else "\n" for row in found]
    end = start + len(found)
    for at, (rows, low) in enumerate(stages, 1):
        half = len(rows) // 2
        address = -(-end // half)
        reads += [*load, _push(address), _line(_ADD), *low]
        data.append("\n" * (address * half - end))
        stored = "0" if invert and at == len(stages) else "1"
        data += [_line(1) if row == stored else "\n" for row in rows]
        end = address * half + len(rows)
    return "".join([*reads, *tail, *data])


#: The first line after the jump over a state machine's table.
_TABLE = 5


def _walked(found: Machine, n: int) -> str:
    """Return one loop moving a state machine whose table is lines it jumps over.

    A state is the address of its two lines, each holding its move's address;
    its answer is the line two rows a state further on.  The stack holds the
    address, and cell 2 the inputs read, as in :func:`_loop`.
    """
    states = len(found.answers)
    table = [0] * (4 * states - 1)
    for state, (zero, one, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        for bit, to in enumerate((zero, one)):
            table[2 * state + bit] = 0 if to is None else _TABLE + 2 * to
        table[2 * (states + state)] = int(bool(answer))
    counter = [_push(2), _line(_LOAD), "\n"]
    body = [
        *counter,
        _line(_LOAD),
        _line(1),
        _line(_CHICKEN),
        _line(_CHICKEN),
        _line(_CMP),
        _line(_CMP),
        _line(_ADD),
        _line(_LOAD),
        "\n",
        *counter,
        _push(1),
        _line(_ADD),
        _push(2),
        _line(7),
        *counter,
        _push(n),
        _line(_SUB),
    ]
    back = len(body) + 4
    body += [_push(0), _push(back), _line(_SUB), _line(_JUMP)]
    program = [
        _push(1),
        _push(len(table)),
        _line(_JUMP),
        *(_line(value) if value else "\n" for value in table),
        _push(0),
        _push(2),
        _line(7),
        _push(_TABLE + 2 * found.start),
        *body,
        _push(2 * states),
        _line(_ADD),
        _line(_LOAD),
        "\n",
        # The exit a last empty line stands for: the load's operand stays.
        "\n",
    ]
    return "".join(program)


def chicken(truth_table: str) -> str:
    """Build a Chicken program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        # Explicit exit prints the pad zero; add the final data cell 1 for one.
        return _line(_ADD) + "\nchicken" if truth_table[0] == "1" else "\n"
    rows = read_at(truth_table, essential, n)
    shipped = _program(rows, essential)
    folds = [_folded(truth_table, n, quarter=q) for q in (False, True)]
    folds += _summed(rows, essential)
    folds += _split(truth_table, n)
    if (found := machine(truth_table)) is not None:
        folds.append(_walked(found, n))
    best = min([shipped, *(f for f in folds if f is not None)], key=len)
    # The loader pads the code with one EXIT, so a closing empty line (an
    # explicit EXIT) is the same cell: drop it.
    return best.removesuffix("\n")


def chicken_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return chicken(request.table)
