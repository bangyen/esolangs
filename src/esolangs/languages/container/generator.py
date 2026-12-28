"""Generate Container programs: a timed threshold sum, a packed lookup or a walk.

The empty container reads one bit per pulse and the shortest of three programs
ships.  In the threshold sum, each bit latches into its own container and one gate
dip adds the binary weights to a row counter, so ``OUT`` is a prefix sum with one
line per step in the table (:func:`_threshold_program`, halting in ``2n + 2``
ticks).  The packed lookup (:func:`_packed_program`) selects a word by its signed
differences, each input held in ``IN`` for the ticks it counts, then strips the
word's leading set bit every tick; when to stop is the row in the word, and the
parity of the ticks is the answer.  A word holds O(T^(1/3)) rows.  A period
decode (:func:`_period_program`) of four- or eight-row words races both: the
word is a stop time, the row sets an odd wrap period, and the answer is the
parity of the first wrap past the stop time (random n=8: 0.796).  A table that at
most 127 states answer races a container holding the state (:func:`_walked`; two
adjacent ones at n=12: 2,235 -> 189 chars, 2026-12-26).  Constants use a two-state
pulse and countdown.

Size:
    A threshold sum is one line per table step; n=8 constant zero: 65 chars;
    n=6 random 1847: 329 chars, n=10 parity: 158 chars, n=10 random 1847: 1,483 chars.
"""

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Iterator, Sequence
from functools import cache
from itertools import accumulate, count, groupby, product
from math import isqrt, lcm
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
from esolangs.languages.container.interpreter import _Machine
from esolangs.runtime._program import Program
from esolangs.runtime.io import ScriptedIO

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

    The reader alternates 0, 1 on its own (``1 <=0``, ``-1 >=1``), so input
    ``k`` sits in ``IN`` on tick ``2k + 1``.  ``J`` is ``2S + bit + 1`` for the one tick
    after and 0 otherwise, and each of ``S``'s rules is the change in the
    move as ``J`` passes it, so ``S`` moves once a read.  The last ``J`` is
    ``2K`` higher, and ``OUT`` takes the answer of the move it names, so the
    run halts in ``2n + 2`` ticks.  ``J`` is not counted for an ignored
    input, one rule crashing it to 0.
    """
    states, size = len(found.answers), len(found.moves)
    pairs = list(product(range(states), range(size)))
    crash = 4 * size * (states + 1)
    lines = ["T:", "1 T>=", ":", "1 <=0", "-1 >=1", f"-2 T>={2 * n}", "IN:"]
    lines += ["J:", "1 >=1", "1 IN>=49", f"-{crash} <=0"]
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
        default = min(thresholds, key=len)
        periods = [
            period
            for lookup in lookups
            for s in (2, 3)
            if (period := _period_program(n, *lookup, s, len(default)))
        ]
        return balance_container(truth_table, default, periods)
    programs = [_shorter(n, *lookup, width) for lookup in lookups]
    if width is None:
        return min(programs, key=len)
    # One that fits the width comes before a shorter one that does not.
    return min(programs, key=lambda text: (max(width, grid_width(text)), len(text)))


def _shorter(n: int, weights: Sequence[int], projected: str, width: int | None) -> str:
    """Return the threshold rules, packed lookup or period decode, at ``width``."""
    program = _threshold_program(n, weights, projected)
    lookup = _packed_program(n, weights, projected)
    # A narrow delta can expand into exponentially many single-unit rules.
    if (
        lookup
        and len(lookup) < len(program)
        and (width is None or grid_width(lookup) <= width)
    ):
        program = lookup
    elif width is not None and grid_width(program) > width:
        return _narrow_rules(program, width)
    if width is not None:
        return program
    for s in (2, 3):
        period = _period_program(n, weights, projected, s, len(program))
        if period and len(period) < len(program):
            program = period
    return program


def _constant(truth_table: str, n: int) -> str | None:
    """Return a constant table's program: one pulse per two ticks."""
    if len(set(truth_table)) > 1:
        return None
    return (
        f"T={n}:\n-1 <=0\n:\n1 <=0\n-1 >=1\n"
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


#: A period decode's stop times lie in ``[lo, lo + _WINDOW)``.  A row-time
#: bound, not a searched constant: it holds every row under about 4,100 ticks
#: past the reads (uncapped, the n=8 random tables are 0.8% shorter).
_WINDOW = 4000

_Layout = tuple[list[int], list[int], int, list[range]]


def _period_layout(n: int, weights: Sequence[int], s: int) -> _Layout | None:
    """Return the reads of the packed lookup with ``2**s`` rows a word."""
    essential = [k for k in range(n) if weights[k]]
    if not 1 <= s < len(essential):
        return None
    size = 1 << s
    units = [0] * n
    for place, k in enumerate(essential):
        units[k] = (size if place < s else 1 << n) >> place + 1
    reads = [0, *accumulate(max(2, unit) for unit in units)]
    ticks = [
        range(at + 1, at + 1 + unit) for at, unit in zip(reads, units, strict=False)
    ]
    return essential, reads, essential[s], ticks


def _period_skeleton(
    n: int, weights: Sequence[int], s: int
) -> tuple[list[str], tuple[str, str, str, str], int]:
    """Return the lines before the word, the four names and the settled tick.

    The low count ``l`` is doubled (``2 IN>=``), so the wrap counter ``q``
    runs with period ``2l + 1``: odd for every row.
    """
    layout = _period_layout(n, weights, s)
    assert layout is not None
    _essential, reads, split, ticks = layout
    size, blocks = 1 << s, (1 << n) >> s
    identifiers = _free_names(_RESERVED)
    low, high, word, wrap, *masks = (next(identifiers) for _ in range(6))
    lines = [*_CLOCK]
    for i, tick in enumerate(reads[:-1]):
        lines += [f"{2 - (i == 0)} T>={tick or ''}", f"-2 T>={tick + 1}"]
    lines[-1] = "IN:"
    lowticks = {t for run in ticks[:split] for t in run}
    counted = _counter(low, lowticks, max(lowticks) + 1, masks[0])
    counted[-1] = counted[-1].replace("1 IN>=", "2 IN>=", 1)
    lines += counted
    lines += _pulsed(high, ticks[split:], blocks, masks[1], reads[-2] + 1)
    gate = max(reads[-2] + 1, *(run.stop - 1 for run in ticks if run))
    lines += [f"{wrap}:", "1 T>=", f"-{2 * size} {wrap}>={low}"]
    return lines, (low, high, word, wrap), gate + 2


def _period_tail(
    names: tuple[str, str, str, str],
    start: int,
    deltas: list[tuple[int, int]],
    blocks: int,
) -> list[str]:
    """Return the word's stop times, ``OUT`` and the print on the first wrap past it."""
    low, high, word, wrap = names
    lines = [f"{word}={start}:"]
    lines += [f"{delta} {high}>={blocks + block}" for block, delta in deltas if delta]
    lines += ["OUT=48:", "1 OUT<=48", "-1 OUT>=49"]
    lines += ["PRINT:", f"1 {wrap}>={low}", f"-1 {word}>=T", "EXIT=1:", "-1 PRINT>=1"]
    return lines


@cache
def _period_patterns(
    n: int, kept: tuple[bool, ...], s: int
) -> dict[tuple[str, ...], list[int]] | None:
    """Map each word of answers to the stop times in the window that print it.

    Each row ``l`` runs once with a stop time no run reaches; from the settled
    tick on, the wrap and ``OUT`` repeat with period ``P = 2(a + 1)``, which
    the run must show.  A stop time ``W`` prints at the first wrap from
    ``W + 1``, and the answer is ``OUT`` a tick later.
    """
    lines, names, settled = _period_skeleton(n, kept, s)
    essential = [k for k in range(n) if kept[k]]
    low, _high, _word, wrap = names
    code = lines + _period_tail(names, 10**9, [], (1 << n) >> s)
    size = 1 << s
    horizon = settled - 2 + 8 * (4 * size + 4)
    periods = []
    for row in range(size):
        bits = ["0"] * n
        for place, k in enumerate(essential[:s]):
            bits[k] = str(row >> (s - 1 - place) & 1)
        machine = _Machine(code, ScriptedIO("".join(bits)))
        trace = []
        for tick in range(horizon):
            values = machine.var
            if values["T"] != tick:
                raise RuntimeError(f"period decode: T is {values['T']} at tick {tick}")
            trace.append((values[wrap] >= values[low], values["OUT"], values[low]))
            machine.step()
        body = trace[settled:]
        a = body[0][2]
        period = 2 * (a + 1)
        if any(state[2] != a for state in body) or any(
            body[i][:2] != body[i + period][:2] for i in range(len(body) - period)
        ):
            return None
        if not any(state[0] for state in body[:period]):
            return None
        periods.append((period, body))
    span = min(lcm(*(period for period, _ in periods)), _WINDOW)
    patterns: dict[tuple[str, ...], list[int]] = {}
    for stop in range(settled, settled + span):
        word = []
        for period, body in periods:
            tick = stop + 1
            while not body[(tick - settled) % period][0]:
                tick += 1
            word.append("1" if body[(tick + 1 - settled) % period][1] == 49 else "0")
        patterns.setdefault(tuple(word), []).append(stop)
    return patterns


def _period_program(
    n: int, weights: Sequence[int], table: str, s: int, beat: int
) -> str | None:
    """Print the parity of a tick: the first wrap of ``q`` past the word's stop time.

    The word container holds a stop time ``W_b`` whose eight-row (or four-row)
    pattern of print parities is block ``b``'s answers.  PRINT turns on at the
    first wrap of ``q`` (period ``2l + 1``) after ``T`` passes ``W_b``, and
    ``OUT`` toggles every tick.  An exact shortest path over the occurrences
    of each block's pattern in the window minimises the deltas' digits.  None
    if a pattern is missing, or if no program could come in under ``beat``.
    """
    if len(table) != 1 << n or _period_layout(n, weights, s) is None:
        return None
    size, blocks = 1 << s, (1 << n) >> s
    words = [
        tuple(table[b + blocks * row] for row in range(size)) for b in range(blocks)
    ]
    lines, names, settled = _period_skeleton(n, weights, s)
    # Every program is at least this long: a changed word needs a rule.
    least = len("\n".join([*lines, *_period_tail(names, settled, [], blocks)]))
    least += sum(
        len(f"\n1 {names[1]}>={blocks + b}")
        for b in range(1, blocks)
        if words[b] != words[b - 1]
    )
    if least >= beat:
        return None
    patterns = _period_patterns(n, tuple(bool(w) for w in weights), s)
    if patterns is None or any(w not in patterns for w in words):
        return None
    chain = _cheapest_stops([patterns[w] for w in words])
    deltas = [(b, chain[b] - chain[b - 1]) for b in range(1, blocks)]
    return "\n".join(lines + _period_tail(names, chain[0], deltas, blocks))


def _cheapest_stops(choices: list[list[int]]) -> list[int]:
    """Pick one stop time a block, fewest digits in the first and the deltas.

    An unchanged stop time costs nothing, any other ``len(str(delta)) + 1``;
    ties go to the smaller stop time.  Each step asks, per digit count, for
    the cheapest earlier stop time in that delta's range (a sparse table).
    """
    costs = {stop: len(str(stop)) for stop in choices[0]}
    back: list[dict[int, int]] = []
    for choice in choices[1:]:
        cheapest = _Cheapest(costs)
        new, links = {}, {}
        for stop in choice:
            options = [(costs[stop], stop)] if stop in costs else []
            for digits in range(1, len(str(_WINDOW)) + 2):
                # stop - V has ``digits`` characters: V below stop, or above it.
                spans = [(stop - 10**digits + 1, stop - 10 ** (digits - 1))]
                if digits > 1:
                    spans.append(
                        (stop + 10 ** (digits - 2), stop + 10 ** (digits - 1) - 1)
                    )
                for lo, hi in spans:
                    if found := cheapest(lo, hi):
                        options.append((found[0] + digits + 1, found[1]))
            new[stop], links[stop] = _least(options)
        back.append(links)
        costs = new
    _cost, stop = _least([(cost, stop) for stop, cost in costs.items()])
    chain = [stop]
    for links in reversed(back):
        stop = links[stop]
        chain.append(stop)
    return chain[::-1]


def _least(pairs: list[tuple[int, int]]) -> tuple[int, int]:
    """The least ``(cost, stop)``: a shortest path's step, not a size race."""
    best = pairs[0]
    for pair in pairs[1:]:
        if pair < best:
            best = pair
    return best


class _Cheapest:
    """The least ``(cost, stop)`` with ``stop`` in a range, by a sparse table."""

    def __init__(self, costs: dict[int, int]) -> None:
        self.stops = sorted(costs)
        self.table = [[(costs[stop], stop) for stop in self.stops]]
        # Plain counts, not lengths: the race hooks force a len-vs-len test.
        count, half = len(self.stops), 1
        while 2 * half <= count:
            row = self.table[-1]
            self.table.append(
                [
                    _least(row[i : i + half + 1 : half])
                    for i in range(count - 2 * half + 1)
                ]
            )
            half *= 2

    def __call__(self, lo: int, hi: int) -> tuple[int, int] | None:
        i, j = bisect_left(self.stops, lo), bisect_right(self.stops, hi)
        if i >= j:
            return None
        level = (j - i).bit_length() - 1
        row = self.table[level]
        return _least([row[i], row[j - (1 << level)]])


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


def balance_container(table: str, default: str, periods: Sequence[str] = ()) -> str:
    """Return the squarest of the narrowed default, blocks, walks and periods."""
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
    for text in periods:
        candidates += [text, _narrow_rules(text, isqrt(CELL_ASPECT * len(text)))]
    return min(candidates, key=balance_score)


def container_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output right-aligns the rules' deltas."""
    if request.balance:
        return align_fields(_program(request.table, balance=True), 1)
    return container(request.table, request.width)
