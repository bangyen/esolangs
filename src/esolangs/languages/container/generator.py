"""Generate Container programs: a timed threshold sum, a packed lookup or a walk.

The empty container reads one bit per pulse and the shortest of three programs
ships.  In the threshold sum, each bit latches into its own container and one gate
dip adds the binary weights to a row counter, so ``OUT`` is a prefix sum with one
line per step in the table (:func:`_threshold_program`, halting in ``2n + 2``
ticks).  The packed lookup (:func:`_packed_program`) selects a word by its signed
differences, each input held in ``IN`` for the ticks it counts, then strips the
word's leading set bit every tick; when to stop is the row in the word, and the
parity of the ticks is the answer.  A word holds O(T^(1/3)) rows.  A table that at
most 127 states answer races a container holding the state (:func:`_walked`; two
adjacent ones at n=12: 2,235 -> 189 chars, 2026-12-26).  Constants use a two-state
pulse and countdown.

Size:
    A threshold sum is one line per table step; n=8 constant zero: 88 chars;
    n=6 random 1847: 466 chars, n=10 parity: 182 chars, n=10 random 1847: 1,483 chars.
"""

from collections.abc import Iterable, Iterator, Sequence
from itertools import accumulate, count, groupby, product
from math import isqrt
from string import ascii_letters

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    short_name,
)
from esolangs.generation.lookup import change_points
from esolangs.generation.machine import Machine
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.runtime._program import Program

#: The names Container gives its own meaning, which a generated container
#: may not take.  The names draw from a mixed-case alphabet and so reach
#: ``T`` at index 45 and ``IN`` at 1859 -- both inside the name count of a
#: large tree, so the collision is live rather than defensive.
_RESERVED = frozenset({"EXIT", "IN", "OUT", "PRINT", "T"})


#: The tick ``T`` and the empty-named reader.  ``T>=`` compares ``T`` with the
#: reader, whose rules are +1, -2, +2, ... at rising ticks: it starts at 0 with
#: ``T`` and gains at most what ``T`` gains, so the rule holds on every tick.
_CLOCK = ("T:", "1 T>=", ":")


def _free_names(taken: Iterable[str]) -> Iterator[str]:
    """Yield the shortest letter names not in ``taken``."""
    for index in count():
        name = short_name(index, ascii_letters)
        if name not in taken:
            yield name


def _threshold_program(n: int, weights: Sequence[int], truth_table: str) -> str:
    """Build the threshold sum: ``2n + 2`` ticks and a line a step of the table.

    Each weighed bit is latched into its own container; a one-tick gate dip then
    lets every latch add its weight to a row counter in a single tick.  ``OUT``
    is the prefix sum ``base + sum(d[r] for r if row >= r)``, one ``+-1 C>=r``
    line per nonzero ``d``, every one firing in the single tick the counter is
    live.  A mirrored (bit-reversed) order was retired ([ablations.mirror_race]).
    """
    base, steps = _threshold_steps(truth_table)

    identifiers = _free_names(_RESERVED)
    counter, gate = next(identifiers), next(identifiers)
    latches = [next(identifiers) for _ in range(n)]
    windows = [next(identifiers) for _ in range(n)]

    lines = _threshold_pulse_lines(n)
    lines += _threshold_window_lines(windows, latches, weights)
    lines += _threshold_counter_lines(gate, counter, weights, latches, 2 * n)
    lines += _threshold_output_lines(counter, base, steps, 2 * n + 1)
    return "\n".join(lines)


def _threshold_steps(
    truth_table: str,
) -> tuple[int, list[tuple[int, int]]]:
    """Return the base bit and signed canonical change points."""
    return int(truth_table[0]), [
        (row, 1 if truth_table[row] == "1" else -1)
        for row in change_points(truth_table)
    ]


def _threshold_pulse_lines(n: int) -> list[str]:
    """Return the tick pulse and the unmatched ``IN`` declaration."""
    lines = [*_CLOCK, "1 T>="]
    for k in range(1, n):  # left on after the last, so there is no n+1th read
        lines.extend((f"-2 T>={2 * k - 1}", f"2 T>={2 * k}"))
    lines.append("IN=50:")  # a value no real byte matches
    return lines


def _threshold_window_lines(
    windows: list[str], latches: list[str], weights: Sequence[int]
) -> list[str]:
    """Return each weighed input's window and the latch it feeds."""
    # Window k is 49 for exactly the tick input k sits in IN and 65 or more
    # otherwise, so ``IN>=window`` holds exactly when that bit is a one.  The
    # last keeps falling, and its latch is summed before that shows.
    lines: list[str] = []
    for k, weight in enumerate(weights):
        if not weight:
            continue
        window = windows[k]
        lines += [f"{window}=65:", f"-16 T>={2 * k}"]
        if k < len(weights) - 1:
            lines.append(f"32 T>={2 * k + 1}")
        lines += [f"{latches[k]}:", f"1 IN>={window}"]
    return lines


def _threshold_counter_lines(
    gate: str,
    counter: str,
    weights: Sequence[int],
    latches: list[str],
    tick: int,
) -> list[str]:
    """Return the dipping gate, the counter and its weighted latch rules."""
    # The gate rests at 2 and is first 1 at ``tick``, so a latch at 1 clears it
    # then: the counter takes every weight in that tick.  ``OUT`` last reads the
    # counter a tick later, before what later ticks add.
    lines = [f"{gate}=2:", f"-1 T>={tick - 1}", f"{counter}:"]
    for k, weight in enumerate(weights):
        if weight:
            lines.append(f"{weight} {latches[k]}>={gate}")
    return lines


def _threshold_output_lines(
    counter: str, base: int, steps: list[tuple[int, int]], tick: int
) -> list[str]:
    """Return ``OUT`` with its step rules, then ``PRINT`` and ``EXIT``."""
    lines = [f"OUT={_ASCII_ZERO + base}:"]
    lines.extend(f"{delta} {counter}>={row}" for row, delta in steps)
    lines.extend(("PRINT:", f"1 T>={tick}", "EXIT=1:", f"-1 T>={tick}"))
    return lines


def _narrow_rule_parts(program: str, width: int) -> list[str | tuple[int, str]]:
    """Reduce numeric conditions to factors, retaining deltas before their partition."""
    lines = program.splitlines()
    occupied = {
        line[:-1].split("=", 1)[0] for line in lines if line.endswith(":")
    } | _RESERVED
    identifiers = _free_names(occupied)
    constants: dict[str, str] = {}
    declarations: list[str] = []
    declared: set[str] = set()
    output: list[str | tuple[int, str]] = []
    for line in lines:
        if line.endswith(":"):
            output.append(line)
            continue
        delta_text, condition = line.split()
        delta = int(delta_text)
        operator = "<=" if "<=" in condition else ">="
        left, right = condition.split(operator)
        if len(f"{delta} {condition}") > width and right.isdecimal():
            if right not in constants:
                constants[right] = next(identifiers)
            name = constants[right]
            # ``Container<=Constant`` only: a named bound flips to ``>=``.
            replacement = f"{left}>={name}" if operator == ">=" else f"{name}>={left}"
            declaration = f"{name}={right}:"
            if max(len(declaration), len(f"{delta} {replacement}")) < len(line):
                condition = replacement
                if name not in declared:
                    declarations.append(declaration)
                    declared.add(name)
        output.append((delta, condition))
    return output + declarations


def _narrow_rules(program: str, width: int) -> str:
    """Reduce numeric conditions to factors and partition deltas into complete rules."""
    output: list[str] = []
    for part in _narrow_rule_parts(program, width):
        if isinstance(part, str):
            output.append(part)
            continue
        delta, condition = part
        # Splitting a delta under one condition leaves every synchronous tick equal.
        digits = max(1, width - len(condition) - 1 - (delta < 0))
        bound = 10 ** min(digits, len(str(abs(delta)))) - 1
        quotient, remainder = divmod(abs(delta), bound)
        sign = "-" if delta < 0 else ""
        output.extend(f"{sign}{bound} {condition}" for _ in range(quotient))
        if remainder:
            output.append(f"{sign}{remainder} {condition}")
    return "\n".join(output)


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Return containers holding a state machine's state, whatever ``n``.

    ``P`` alternates 1, 0 and the reader copies it, so input ``k`` sits in
    ``IN`` on tick ``2k + 1``.  ``J`` is ``2S + bit + 1`` for the one tick
    after and 0 otherwise, and each of ``S``'s rules is the change in the
    move as ``J`` passes it, so ``S`` moves once a read.  The last ``J`` is
    ``2K`` higher, and ``OUT`` takes the answer of the move it names, so the
    run halts in ``2n + 2`` ticks.  ``J`` is not counted for an ignored
    input, one rule crashing it to 0.
    """
    states, size = len(found.answers), len(found.moves)
    pairs = list(product(range(states), range(size)))
    crash = 4 * size * (states + 1)
    lines = ["T:", "1 T>=", "P=1:", "-1 P>=1", "1 P<=0"]
    lines += [":", "1 P>=1", "-1 P<=0", f"-2 T>={2 * n}", "IN:"]
    lines += ["J:", "1 P<=0", "1 IN>=49", f"-{crash} P>=1"]
    lines += [f"{size} S>={state}" for state in range(1, states)]
    for skipped, run in groupby(range(n - 1), lambda k: k not in used):
        if skipped:
            ks = list(run)
            lines += [
                f"-{crash} T>={2 * ks[0] + 1}",
                f"{crash} T>={2 * ks[-1] + 2}",
            ]
    lines += [
        f"{len(pairs)} T>={2 * n - 1}",
        f"S={found.start}:" if found.start else "S:",
    ]
    last = 0
    for j, (state, bit) in enumerate(pairs, 1):
        to = found.moves[bit][state]
        change = 0 if to is None else to - state
        if change != last:
            lines.append(f"{change - last} J>={j}")
        last = change
    # An ignored last input moves nothing, and a move no row takes answers 0.
    ends = [
        state if n - 1 not in used else found.moves[bit][state] for state, bit in pairs
    ]
    answers = [int(end is not None and bool(found.answers[end])) for end in ends]
    lines.append(f"OUT={_ASCII_ZERO + answers[0]}:")
    lines += [
        f"{answers[at] - answers[at - 1]} J>={len(pairs) + at + 1}"
        for at in range(1, len(answers))
        if answers[at] != answers[at - 1]
    ]
    lines += ["PRINT:", f"1 T>={2 * n}", "EXIT=1:", f"-1 T>={2 * n + 1}"]
    return "\n".join(lines)


def _walks(table: str, n: int) -> list[str]:
    return [_walked(found, used, n) for found, used in walks(table, n)]


def container(truth_table: str, width: int | None = None) -> str:
    """Build Container rules; narrow widths factor constants and deltas."""
    best = _program(truth_table, width)
    for walk in _walks(truth_table, _validate_truth_table(truth_table)):
        program = walk if width is None else _narrow_rules(walk, width)
        # A narrow walk must be no wider than what it replaces.
        if len(program) < len(best) and (
            width is None or grid_width(program) <= max(width, grid_width(best))
        ):
            best = program
    return best


def _program(
    truth_table: str, width: int | None = None, *, balance: bool = False
) -> str:
    n = _validate_truth_table(truth_table)
    if constant := _constant(truth_table, n):
        return constant if width is None else _narrow_rules(constant, width)
    lookups = [
        input_weights(truth_table, n, essential=kept)
        for kept in readings(truth_table, n)
    ]
    if balance:
        thresholds = [_threshold_program(n, *lookup) for lookup in lookups]
        return balance_container(truth_table, min(thresholds, key=len))
    programs = [_shorter(n, *lookup, width) for lookup in lookups]
    if width is None:
        return min(programs, key=len)
    # One that fits the width comes before a shorter one that does not.
    return min(programs, key=lambda text: (max(width, grid_width(text)), len(text)))


def _shorter(n: int, weights: Sequence[int], projected: str, width: int | None) -> str:
    """Return the threshold rules or the packed lookup, at ``width`` if given."""
    program = _threshold_program(n, weights, projected)
    lookup = _packed_program(n, weights, projected)
    # A narrow delta can expand into exponentially many single-unit rules.
    if (
        lookup
        and len(lookup) < len(program)
        and (width is None or grid_width(lookup) <= width)
    ):
        return lookup
    if width is None or grid_width(program) <= width:
        return program
    return _narrow_rules(program, width)


def _constant(truth_table: str, n: int) -> str | None:
    """Return a constant table's program: one pulse per two ticks."""
    if len(set(truth_table)) > 1:
        return None
    return (
        f"T={n}:\n-1 P>=1\nP=1:\n-1 P>=1\n1 P<=0\n:\n"
        "1 P>=1\n-1 P<=0\n"
        f"IN:\nOUT={_ASCII_ZERO + int(truth_table[0])}:\n"
        "PRINT:\n1 T<=0\nEXIT:\n1 T<=0"
    )


def _blocks(table: str) -> str | None:
    """Return the packed lookup of ``table``, its ignored inputs dropped."""
    n = _validate_truth_table(table)
    return _packed_program(n, *input_weights(table, n))


def _packed_program(n: int, weights: Sequence[int], table: str) -> str | None:
    """Select a word of ``S = 2**s`` rows and take one of its bits, or None.

    The first ``s`` essential inputs count to the row ``l``, the others to the
    word; both counts show for one tick (:func:`_pulsed`).  ``thr`` becomes
    ``2**l - 1`` and ``word`` its value, which then loses its leading set bit
    every tick.  The first tick it is not above ``thr`` prints ``OUT``, which
    has swapped ``0`` and ``1`` every tick: the answer is the parity of the
    word's bits from ``l`` up, so the word is its rows' differences.
    """
    essential = [k for k in range(n) if weights[k]]
    s = len(essential) // 3 + 1
    if s >= len(essential):
        return None
    size, blocks = 1 << s, len(table) >> s
    units = [0] * n
    for place, k in enumerate(essential):
        units[k] = (size if place < s else len(table)) >> place + 1
    reads = [0, *accumulate(max(2, unit) for unit in units)]
    split = essential[s]
    ticks = [
        range(at + 1, at + 1 + unit) for at, unit in zip(reads, units, strict=False)
    ]
    identifiers = _free_names(_RESERVED)
    low, high, word, thr, *masks = (next(identifiers) for _ in range(6))
    lines = [*_CLOCK]
    for i, tick in enumerate(reads[:-1]):
        lines += [f"{2 - (i == 0)} T>={tick or ''}", f"-2 T>={tick + 1}"]
    lines[-1] = "IN:"  # the last read leaves the reader on
    lines += _pulsed(low, ticks[:split], size, masks[0])
    # An input ignored at the end is read before the word shows.
    lines += _pulsed(high, ticks[split:], blocks, masks[1], reads[-2] + 1)
    gate = max(reads[-2] + 1, *(run.stop - 1 for run in ticks if run))
    lines.append(f"{thr}:")
    lines += [f"{1 << i} {low}>={size + i + 1}" for i in range(size - 1)]
    # Held above every ``thr`` through ``gate``.
    lines += [f"{word}={1 << size}:", f"{1 << size} T<={gate}", f"-1 {word}>=1"]
    lines += [f"-{1 << i} {word}>={2 << i}" for i in range(size)]
    previous = 0
    for block in range(blocks):
        rows = int(table[block::blocks][::-1], 2)
        value = rows ^ rows >> 1
        if value != previous:
            lines.append(f"{value - previous} {high}>={blocks + block}")
        previous = value
    lines += [f"OUT={_ASCII_ZERO + (gate + 1) % 2}:", "1 OUT<=48", "-1 OUT>=49"]
    lines += ["PRINT:", f"1 {thr}>={word}", "EXIT=1:", f"-1 {thr}>={word}"]
    return "\n".join(lines)


def _pulsed(
    name: str, runs: Sequence[range], offset: int, mask: str, least: int = 0
) -> list[str]:
    """Count the ones in ``runs``, shown over ``offset`` for one tick, not before."""
    ticks = {tick for run in runs for tick in run}
    last = max(least, *ticks)
    return [
        *_counter(name, ticks, last, mask),
        f"{offset} T>={last}",
        f"-{3 * offset} T>={last + 1}",
    ]


def _counter(name: str, ticks: set[int], last: int, mask: str) -> list[str]:
    """Declare ``name`` adding one on each tick in ``ticks`` that ``IN`` is 1.

    Uncounted ticks through ``last`` are masked: a leading run alone clamps the
    empty counter at 0, anything else raises a mask above ``'1'``.
    """
    skipped = [t for t in range(1, last + 1) if t not in ticks]
    if not skipped:
        return [f"{name}:", "1 IN>=49"]
    if skipped == list(range(1, len(skipped) + 1)):
        return [f"{name}:", "1 IN>=49", "-1 T>=0", f"1 T>={len(skipped) + 1}"]
    # The mask's old value at tick t is 49 when t counts, 50 otherwise.
    values = [49 if t in ticks else 50 for t in range(last + 1)]
    lines, rate = [f"{mask}={values[1]}:"], 0
    for t in range(1, last):
        step = values[t + 1] - values[t]
        if step != rate:
            lines.append(f"{step - rate} T>={t}")
            rate = step
    return [*lines, f"{name}:", f"1 IN>={mask}"]


def balance_container(table: str, default: str) -> str:
    """Return the squarest of the narrowed default, a block program and the walks."""
    if default.startswith("T="):
        return default
    # Narrowing at w costs no characters until a rule stops fitting, so the
    # square side is isqrt(CELL_ASPECT * characters).  The block program joins
    # from n=4 ([ablations.balance_blocks]).
    candidates = [_narrow_rules(default, isqrt(CELL_ASPECT * len(default)))]
    if len(table) >= 16:
        candidates += filter(None, [_blocks(table)])
    candidates += [
        _narrow_rules(text, isqrt(CELL_ASPECT * len(text)))
        for text in _walks(table, len(table).bit_length() - 1)
    ]
    return min(candidates, key=balance_score)


def container_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output right-aligns the rules' deltas."""
    if request.balance:
        return align_fields(_program(request.table, balance=True), 1)
    return container(request.table, request.width)
