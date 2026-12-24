"""Generate Container programs with a timed threshold sum or packed lookup.

Constants use a two-state pulse and countdown.  Otherwise the empty container
reads one bit per pulse and the shorter of a threshold sum and a packed lookup
ships.  In the threshold sum, each bit latches into its own
container and one gate dip adds the binary weights to a row counter, so
``OUT`` is a prefix sum with one line per step in the table
(:func:`_threshold_program`, halting in ``2n + 2`` ticks); interchangeable
inputs share a weight there, a symmetric table's steps those of its counts.
Where the leading inputs leave only two tables, a threshold sum finds which and
a second takes that bit for its first input (:func:`_split_program`).
A table that at most 127 states answer also races a container holding the
state (:func:`_walked`; two adjacent ones at n=12: 2,235 -> 189 chars), and
one that takes a bit of each half a move (a shared bit: 1,334 -> 443).
The packed lookup selects
a word by its signed differences, each input held in ``IN`` for the ticks it
counts, and decodes one bit in ``2S + 2`` more ticks.  The block size ``S`` is
linear in n.

Size:
    A threshold sum is one line per table step; n=8 constant zero: 88 chars;
    n=6 random 1847: 560 chars, n=10 parity: 182 chars, n=10 random 1847: 2,110 chars.
"""

import re
from collections.abc import Iterable, Iterator, Sequence
from itertools import count, groupby, product
from math import isqrt
from string import ascii_letters

from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import (
    _ASCII_ONE,
    _ASCII_ZERO,
    _validate_truth_table,
    short_name,
)
from esolangs.generation.lookup import change_points
from esolangs.generation.machine import Machine, numberings, paired
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    input_weights,
    signed_sums,
    split_lookups,
)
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


def _free_names(taken: Iterable[str]) -> Iterator[str]:
    """Yield the shortest letter names not in ``taken``."""
    for index in count():
        name = short_name(index, ascii_letters)
        if name not in taken:
            yield name


def _threshold_program(
    n: int, weights: Sequence[int], truth_table: str, low: int = 0
) -> str:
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
    if low:
        # The sum starts at -low in the one tick that takes the weights.
        lines.append(f"{-low} T>={2 * n}")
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
    lines = ["T:", "1 T>=T", ":", "1 T>=0"]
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
    *,
    shut: bool = False,
) -> list[str]:
    """Return the dipping gate, the counter and its weighted latch rules."""
    # The gate rests at 2 and is first 1 at ``tick``, so a latch at 1 clears it
    # then: the counter takes every weight in that tick.  ``OUT`` last reads the
    # last counter a tick later, before what later ticks add; another is shut.
    lines = [f"{gate}=2:", f"-1 T>={tick - 1}"]
    if shut:
        lines += [f"2 T>={tick}", f"-1 T>={tick + 1}"]
    lines.append(f"{counter}:")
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


def _split_programs(truth_table: str, n: int) -> list[str]:
    """Return the threshold sums that look two halves up in turn."""
    return [
        _split_program(n, split)
        for split in split_lookups(
            input_weights(truth_table, n),
            lambda lookup: len(change_points(lookup.table)),
        )
    ]


def _split_program(n: int, split: SplitLookup) -> str:
    """Sum the first inputs' weights, then that answer with the later inputs'.

    ``bit`` steps along the first answers while ``one`` is live, then the
    second gate takes it as it does a latch.  ``one`` is emptied a tick later,
    or its steps would fire again; the rest is :func:`_threshold_program`.
    """
    first, weights = split.first, (split.state, *split.second.weights)
    identifiers = _free_names(_RESERVED)
    one, gate, two, late, bit = (next(identifiers) for _ in range(5))
    latches = [next(identifiers) for _ in range(n)]
    windows = [next(identifiers) for _ in range(n)]
    base, steps = _threshold_steps(first.table)
    low = sum(min(weight, 0) for weight in first.weights)

    lines = _threshold_pulse_lines(n)
    # The last latch is read past its own tick too, so no window falls on.
    weighed = [a or b for a, b in zip(first.weights, split.second.weights, strict=True)]
    lines += _threshold_window_lines(windows, latches, [*weighed, 0])
    lines += _threshold_counter_lines(
        gate, one, first.weights, latches, 2 * n, shut=True
    )
    if low:
        lines.append(f"{-low} T>={2 * n}")
    # More than the sum and a tick of its start, and containers clamp at 0.
    emptied = 2 * sum(map(abs, first.weights)) + 1
    lines.append(f"-{emptied} T>={2 * n + 1}")
    lines.append(f"{bit}={base}:")
    lines += [f"{delta} {one}>={row}" for row, delta in steps]
    lines += _threshold_counter_lines(late, two, weights, [bit, *latches], 2 * n + 2)
    low = sum(min(weight, 0) for weight in weights)
    if low:
        lines.append(f"{-low} T>={2 * n + 2}")
    base, steps = _threshold_steps(split.second.table)
    lines += _threshold_output_lines(two, base, steps, 2 * n + 3)
    return "\n".join(lines)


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


def _walked(found: Machine, used: set[int], n: int, held: int = 0) -> str:
    """Return containers holding a state machine's state, whatever ``n``.

    ``P`` alternates 1, 0 and the reader copies it, so input ``k`` sits in
    ``IN`` on tick ``2k + 1``.  ``J`` is ``2S + bit + 1`` for the one tick
    after and 0 otherwise, and each of ``S``'s rules is the change in the
    move as ``J`` passes it, so ``S`` moves once a read.  The last ``J`` is
    ``2K`` higher, and ``OUT`` takes the answer of the move it names, so the
    run halts in ``2n + 2`` ticks.  ``J`` is not counted for an ignored
    input, one rule crashing it to 0.

    With ``held``, a move takes two inputs
    (:func:`~esolangs.generation.machine.paired`), the first read ``held`` reads
    before the second: a chain of cells passes each on, one a tick.  ``J`` is
    then ``4S + 2 * first + second + 1``, and the first ``held`` move nothing.
    """
    states, size = len(found.answers), len(found.moves)
    pairs = list(product(range(states), range(size)))
    crash = 4 * size * (states + 1)
    lines = ["T:", "1 T>=", "P=1:", "-1 P>=1", "1 P<=0"]
    lines += [":", "1 P>=1", "-1 P<=0", f"-2 T>={2 * n}", "IN:"]
    lines += ["J:", "1 P<=0", "1 IN>=49", f"-{crash} P>=1"]
    lines += [f"{size} S>={state}" for state in range(1, states)]
    if held:
        lines.append("2 C1>=1")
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
    # ``IN`` keeps a character two ticks, so the chain is a tick shorter.
    for cell in range(1, 2 * held):
        read, low = (f"C{cell + 1}", 1) if cell < 2 * held - 1 else ("IN", _ASCII_ONE)
        lines += [f"C{cell}:", f"1 {read}>={low}", f"-99 {read}<={low - 1}"]
    lines += ["PRINT:", f"1 T>={2 * n}", "EXIT=1:", f"-1 T>={2 * n + 1}"]
    return "\n".join(lines)


def _walks(table: str, n: int) -> Iterator[str]:
    """Yield walks an input a move, then one an input of each half."""
    for found, used in walks(table, n):
        yield _walked(found, used, n)
    if n % 2 == 0 and n > 2 and (joined := paired(table, n)):
        # A rule a change in the moves: the order of the states sets the count.
        for drawn in (joined, *numberings(joined)):
            yield _walked(drawn, set(range(n // 2, n)), n, n // 2)


def container(truth_table: str, width: int | None = None) -> str:
    """Build Container rules; narrow widths factor constants and deltas."""
    best = _bare_clock(_zero_default(_program(truth_table, width)))
    for split in _split_programs(truth_table, _validate_truth_table(truth_table)):
        narrowed = split if width is None else _narrow_rules(split, width)
        program = _bare_clock(_zero_default(narrowed))
        # A narrow split must be no wider than what it replaces.
        if len(program) < len(best) and (
            width is None or grid_width(program) <= max(width, grid_width(best))
        ):
            best = program
    for walk in _walks(truth_table, _validate_truth_table(truth_table)):
        program = walk if width is None else _narrow_rules(walk, width)
        if len(program) < len(best) and (
            width is None or grid_width(program) <= max(width, grid_width(best))
        ):
            best = program
    return best


#: The tick ``T`` and the empty-named reader ``""`` that every non-constant
#: program opens with.
_CLOCK = "T:\n1 T>=T\n:\n"


def _zero_default(program: str) -> str:
    """Spell ``name=0:`` as ``name:``; the page: "it is set by default to zero"."""
    return re.sub(r"(?m)^([^\s=:]+)=0:$", r"\1:", program)


def _bare_clock(program: str) -> str:
    """Compare the clock with the reader instead of a constant or itself.

    ``T>=`` is ``T`` against the empty-named container.  The reader's rules
    are +1, -2, +2, ... at rising ticks, so the ones firing are a prefix
    summing to at most 1: it starts at 0 with ``T`` and gains at most what
    ``T`` gains, so ``T>=`` holds on every tick, as ``T>=T`` and ``T>=0`` do.
    """
    if not program.startswith(_CLOCK):
        return program
    rest = program[len(_CLOCK) :]
    if rest.startswith("1 T>=0\n"):
        rest = "1 T>=\n" + rest[len("1 T>=0\n") :]
    return "T:\n1 T>=\n:\n" + rest


def _program(
    truth_table: str, width: int | None = None, *, balance: bool = False
) -> str:
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # [ablations.constant_table_audit_20261101]: one pulse per two ticks.
        program = (
            f"T={n}:\n-1 P>=1\nP=1:\n-1 P>=1\n1 P<=0\n:\n"
            "1 P>=1\n-1 P<=0\n"
            f"IN:\nOUT={_ASCII_ZERO + int(truth_table[0])}:\n"
            "PRINT:\n1 T<=0\nEXIT:\n1 T<=0"
        )
        return program if width is None else _narrow_rules(program, width)
    weights, projected = input_weights(truth_table, n)
    program = _threshold_program(n, weights, projected)
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values, so a symmetric table steps ``OUT`` along its answers by count.
    for summed in signed_sums(WeightedLookup(weights, projected)):
        counted = _threshold_program(n, summed.weights, summed.outputs, summed.low)
        program = min(program, counted, key=len)
    if balance:
        return balance_container(truth_table, program)
    if n >= 4:
        # Blocks follow the essential inputs, so an ignored one costs its read.
        low = block_bits(sum(map(bool, weights)))
        lookup = _packed_program(n, weights, low, _words(projected, 1 << low))
        # A narrow delta can expand into exponentially many single-unit rules.
        # Compared as emitted: the lookup's clock spells 2 characters
        # shorter, which a counted sum tying it raw would hide (562 against
        # 564 on 6 of 6,534 tables).
        if len(_bare_clock(_zero_default(lookup))) < len(
            _bare_clock(_zero_default(program))
        ) and (width is None or grid_width(lookup) <= width):
            return lookup
    if width is None or grid_width(program) <= width:
        return program
    return _narrow_rules(program, width)


def _block_word(table: str, block: int, size: int) -> int:
    """Return block ``block`` of ``table`` as an integer, row 0 the top bit."""
    return int(table[block * size : (block + 1) * size], 2)


def block_bits(n: int) -> int:
    """Cap the decoder at fewer than 8n ticks' worth of bit positions."""
    return min(max(1, (n - 2) // 2), (4 * n - 1).bit_length())


def _words(table: str, size: int) -> Iterator[int]:
    return (_block_word(table, h, size) for h in range(len(table) // size))


def _container_blocks(table: str) -> str:
    """Build a program with ``O(sqrt T)`` lines: blocks of ``S = 2**s`` rows.

    The high input bits pick block ``h`` and one rule per block loads its
    ``S``-bit word into ``W`` (a prefix sum of word differences).  The low
    bits ``l`` load ``Lo`` with ``2l``, which counts down one a tick; stage
    ``i`` (a 2-tick period) reads bit ``i`` of ``W`` greedily, moving the
    threshold ``TH`` to ``prefix + 2**(S-1-i)`` while ``i < l``.  Stages
    ``i >= l`` are dead (``Lo <= 0``), so ``TH`` freezes at stage ``l``'s
    threshold and ``W >= TH`` then is bit ``l``.  Each stage's ``Y`` is a
    one-tick pulse (1 alive, 2 alive and set), killed outside its tick.
    """
    n = _validate_truth_table(table)
    s = max(1, (n - 2) // 2)
    weights = [1 << k for k in reversed(range(n))]
    return _packed_program(n, weights, s, _words(table, 1 << s))


def _packed_program(
    n: int, weights: Sequence[int], s: int, words: Iterator[int]
) -> str:
    """Select the word by prefix sums, then decode its low-input position.

    Input k sits in ``IN`` for as many ticks as it counts (its block weight
    if high, twice its weight if low), and the counters ``high`` and ``low``
    each add one per tick ``IN`` holds a one, so a held input needs neither
    window nor latch.  A count past 4S ticks keeps both, adding at the gate
    tick, so ticks stay linear in S.  ``high`` shows its sum plus ``blocks``
    for one tick, and the word rules sit above ``blocks``, so the partial
    sums never select.  ``low``'s mask closes after the last input, which
    stays in ``IN``.
    """
    size = 1 << s
    blocks = 1 << sum(w >= size for w in weights)
    identifiers = _free_names(_RESERVED)
    gate, high, low, word, thr, fin = (next(identifiers) for _ in range(6))
    units = [w // size if w >= size else 2 * w for w in weights]
    latched = [k for k in range(n) if weights[k] >= size and units[k] > 4 * size]
    windows = {k: next(identifiers) for k in latched}
    latches = {k: next(identifiers) for k in latched}
    stages = [next(identifiers) for _ in range(size - 1)]

    held = [units[k] > 0 and k not in windows for k in range(n)]
    reads = [0]
    for k in range(n):
        reads.append(reads[-1] + (max(2, units[k]) if held[k] else 2))
    counted: tuple[set[int], set[int]] = (set(), set())
    for k in range(n):
        if held[k]:
            first = reads[k] + 1
            counted[weights[k] < size].update(range(first, first + units[k]))
    high_ticks, low_ticks = counted
    lines = ["T:", "1 T>=T", ":"]
    for i, tick in enumerate(reads[:-1]):
        lines += [f"{2 - (i == 0)} T>={tick}", f"-2 T>={tick + 1}"]
    lines[-1] = "IN:"  # the last read leaves the reader on
    for k in latched:
        tick = reads[k]
        lines += [
            f"{windows[k]}=65:",
            f"-16 T>={tick}",
            f"32 T>={tick + 1}",
            f"{latches[k]}:",
            f"1 IN>={windows[k]}",
        ]
    gate_tick = max(high_ticks, default=0)
    if latched:
        lines += [
            f"{gate}=2:",
            f"-1 T>={gate_tick - 1}",
            f"2 T>={gate_tick}",
            f"-1 T>={gate_tick + 1}",
        ]
    end = reads[n] if low_ticks else gate_tick
    masks = (next(identifiers) for _ in range(2))
    if high_ticks:
        # ``high`` crashes after its tick, so it needs no closing mask.
        lines += _counter(high, high_ticks, gate_tick, next(masks), close=False)
        lines += [f"{units[k]} {latches[k]}>={gate}" for k in latched]
        lines += [f"{blocks} T>={gate_tick}", f"-{2 * blocks} T>={gate_tick + 1}"]
    if low_ticks:
        lines += _counter(low, low_ticks, end, next(masks), close=True)
        lines.append(f"-1 T>={end + 1}")
    previous = next(words)
    lines.append(f"{word}={previous}:")
    for h, value in enumerate(words, blocks + 1):
        if value != previous:
            lines.append(f"{value - previous} {high}>={h}")
        previous = value
    lines.append(f"{thr}={1 << (size - 1)}:")
    for i, name in enumerate(stages):
        lines += [
            f"-{1 << (size - 2 - i)} {name}>=1",
            f"{1 << (size - 1 - i)} {name}>=2",
        ]
    for i, name in enumerate(stages):
        tick = end + 2 + 2 * i
        lines += [f"{name}:", f"1 {word}>={thr}", f"1 T>={tick}"]
        if i < size - 2:  # nothing reads ``thr`` after the last stage's tick
            lines.append(f"-5 T>={tick + 1}")
        lines += [f"-2 T<={tick - 1}", f"-3 {low}<=0"]
    end += 2 * size
    lines += [
        f"{fin}:",
        f"1 {word}>={thr}",
        f"-2 T<={end - 1}",
        f"OUT={_ASCII_ZERO}:",
        f"1 {fin}>=1",
        "PRINT:",
        f"1 T>={end + 1}",
        "EXIT=1:",
        f"-1 T>={end + 1}",
    ]
    return "\n".join(lines)


def _counter(
    name: str, ticks: set[int], last: int, mask: str, *, close: bool
) -> list[str]:
    """Declare ``name`` adding one on each tick in ``ticks`` that ``IN`` is 1.

    Uncounted ticks through ``last`` (and after it, with ``close``) are
    masked: a leading run alone clamps the empty counter at 0, anything else
    raises a mask above ``'1'``.
    """
    skipped = [t for t in range(1, last + 1) if t not in ticks]
    if not close:
        if not skipped:
            return [f"{name}:", "1 IN>=49"]
        if skipped == list(range(1, len(skipped) + 1)):
            return [f"{name}:", "1 IN>=49", "-1 T>=0", f"1 T>={len(skipped) + 1}"]
    # The mask's old value at tick t is 49 when t counts, 50 otherwise; a
    # closing mask keeps rising past ``last``.
    values = [49 if t in ticks else 50 for t in range(last + 1 + close)]
    lines, rate = [f"{mask}={values[1]}:"], 0
    for t in range(1, last + close):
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
        candidates.append(_container_blocks(table))
    candidates += [
        _narrow_rules(text, isqrt(CELL_ASPECT * len(text)))
        for text in _walks(table, len(table).bit_length() - 1)
    ]
    return min(candidates, key=balance_score)


def container_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output right-aligns the rules' deltas."""
    if request.balance:
        text = _bare_clock(_zero_default(_program(request.table, balance=True)))
        return align_fields(text, 1)
    return container(request.table, request.width)
