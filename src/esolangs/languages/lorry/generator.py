"""Lorry Boolean program generator: a unary row-index lookup run from depot 0.

Depot 0's fuel is infinite, so every test starts and ends there: ``'-'*2k``
then ``'>'*k``, ``-``, ``'<'*k`` leaves exactly ``x_k`` in the tank back
home, and ``[`` enters iff it is 1 with the tank empty again.  The
essential inputs build the row index in depot 1: Horner doubling over the
leading ones, then one multiply and unary weights for the rest.  Doubling
moves the index through the nearest empty depot, an emptied input's where
one exists, since every index unit pays the trip.  Bounded guards
withdraw consecutive unchanged rows in one visit, returning home to test
the withdrawn units.  Each change adjusts the answer in depot 2 by
``t[j] - t[j-1]`` on the next guard's trip; depot 1 is then drained
(unless the chain reached the last index) and the answer moved there.
Inputs the table cannot tell apart share a weight: a group of g is one
digit of g + 1 values, so a symmetric table's index is its count of ones
(n=8 parity 2,770 to 320 chars).  Where the leading inputs leave only two
tables, one lookup finds which and a second reads that bit first
(:func:`_split`).

Small machines run as one loop over the input depots (:func:`_walk`).

Size:
    O(n^2) prefix plus at most 12 chars per row below e = 11, or chunks
    of 16 to 64 rows from e = 11, raced from e = 9, at most 4 a row: a
    chunk is digits of four rows, each a depot's Gray level; n=4 parity: 132
    chars; n=10 random 1847: 4,866 chars; n=12 random 1847: 12,878 chars.
    Steps: O(T), about 16 a row for the index trips once the scratch is
    depot 2; the chunks' decoder takes up to 200,000.

Decisions:
    The index split is the closed-form cheapest: all-unary weights cost
    2^(n+1) chars but no loop, each Horner stage 12d+35+4k for scratch d,
    so unary wins through n = 7. At n = 8 random 1847: 2,308 chars.  Depot
    n+1 as the only scratch costs 4n steps an index unit (T log T).  A
    decision tree refuelling at a staged hub was about 20 times larger.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: From home with an empty tank: add one to depot 1 / depot 2, take one
#: from depot 2. Each returns home with the tank empty.
_INC1, _INC2, _DEC2 = "--->+<", "----->>+<<", "---->>-<<+"
#: Highest digit level: with 0..7 doubled, no move takes more than eight.
TOP_LEVEL = 23
#: A loop at home emptying depot 1 one unit per pass.
_DRAIN = "-[-->-<]"


def _gray(level: int) -> int:
    """Return the digit a level stands for: neighbours differ in one bit."""
    level %= 16
    return level ^ level >> 1


_LEVEL = {_gray(level): level for level in range(16)}


def _test(k: int) -> str:
    """Leave exactly depot ``k``'s 0/1 value in the tank, back at depot 0."""
    return "-" * (2 * k) + ">" * k + "-" + "<" * k


def _add(k: int, w: int) -> str:
    """Add ``w`` times input ``k`` to depot 1 (``k == 1`` drains it first)."""
    if w < 0:
        return _test(k) + "[-->" + "-" * -w + "<" + "+" * -w + "]"
    return _test(k) + "[" + "-" * (w + 2) + ">" + "+" * w + "<" + "]"


def _scratch(n: int, essential: list[int], folded: int) -> int:
    """Return the nearest empty depot once ``folded`` essential inputs are in.

    A folded input's depot was emptied by its test, and an ignored depot 2
    was burned; past them depot ``n + 1`` is always empty.  Travel to the
    scratch is paid per index unit, so the nearest keeps each unit O(1).
    """
    free = [k for k in essential[:folded] if k >= 2]
    if n >= 2 and 2 not in essential:
        free.append(2)
    return min(free, default=n + 1)


def _scale(d: int, w: int) -> str:
    """Move depot 1 into scratch ``d``, ``w`` units for each unit."""
    return "-->-<[" + "-" * (2 * d + w) + ">" * d + "+" * w + "<" * d + "-->-<]"


def _back(d: int) -> str:
    """Return scratch ``d`` to depot 1 one unit at a time."""
    return _test(d) + "[" + _INC1 + _test(d) + "]"


def _plan(n: int, essential: list[int]) -> int:
    """Return how many leading essential inputs Horner doubling folds.

    0 means every input adds its weight in unary.  The cost of each split is
    a closed form in the inputs' depots, so the shortest prefix is chosen
    without building the candidates.
    """
    e = len(essential)

    def unary() -> int:
        if essential == [1]:
            return 0
        return sum(4 * k + 2 * (1 << (e - 1 - i)) + 7 for i, k in enumerate(essential))

    def horner(m: int) -> int:
        cost = 0 if essential[0] == 1 else 4 * essential[0] + 9
        cost += sum(
            12 * _scratch(n, essential, i) + 26 + 4 * k + 9
            for i, k in enumerate(essential[1:m], 1)
        )
        cost += 12 * _scratch(n, essential, m) + 22 + 2 * (1 << (e - m))
        return cost + sum(
            4 * k + 2 * (1 << (e - 1 - i)) + 7
            for i, k in enumerate(essential)
            if i >= m
        )

    best, plan = unary(), 0
    # Folding the last input too costs what adding it does, so m stops short.
    for m in range(2, e):
        if horner(m) < best:
            best, plan = horner(m), m
    return plan


def _prefix(n: int, essential: list[int]) -> str:
    """Leave the essential inputs' row index in depot 1, depot 2 empty."""
    e = len(essential)
    # An ignored input in depot 1 or 2 would corrupt the index or the
    # answer: drain it into the tank and burn it with `[]`.
    prefix = "".join(_test(k) + "[]" for k in (1, 2) if k <= n and k not in essential)
    m = _plan(n, essential)
    if not m:
        if essential == [1]:
            return prefix
        return prefix + "".join(
            _add(k, 1 << (e - 1 - i)) for i, k in enumerate(essential)
        )
    for i, k in enumerate(essential[:m]):
        if i:
            d = _scratch(n, essential, i)
            prefix += _scale(d, 2) + _back(d)
        if k != 1:
            prefix += _test(k) + "[" + _INC1 + "]"
    d = _scratch(n, essential, m)
    prefix += _scale(d, 1 << (e - m)) + _back(d)
    return prefix + "".join(
        _add(k, 1 << (e - 1 - i)) for i, k in enumerate(essential) if i >= m
    )


def _deposit(w: int) -> str:
    """Add ``w`` to depot 1 from home with an empty tank."""
    return "-" * (w + 2) + ">" + "+" * w + "<" if w else ""


def _take(k: int, w: int) -> str:
    """Take ``w`` from depot 1 iff input ``k`` is 1."""
    return _test(k) + "[--" + ">" + "-" * w + "<" + "+" * w + "]"


def _reversed_prefix(n: int, essential: list[int], m: int) -> str:
    """Leave ``T - 1 - row`` in depot 1, depot 2 empty: ``row`` read inverted.

    Input 1, the index's own depot, is complemented first.  A Horner stage
    adds ``1 - b``, one then a loop taking one back; the unary weights are
    deposited at once and each input's loop takes its weight back.
    """
    e = len(essential)
    prefix = "".join(_test(k) + "[]" for k in (1, 2) if k <= n and k not in essential)
    if essential[0] == 1:
        prefix += _flip(1, n + 1)
    first = 1 if not m and essential[0] == 1 else m
    if not m and first:
        prefix += _add(1, 1 << (e - 1))
    for i, k in enumerate(essential[:m]):
        if i:
            d = _scratch(n, essential, i)
            prefix += _scale(d, 2) + _back(d)
        if k != 1:
            prefix += _INC1 + _take(k, 1)
    if m:
        d = _scratch(n, essential, m)
        prefix += _scale(d, 1 << (e - m)) + _back(d)
    prefix += _deposit(sum(1 << (e - 1 - i) for i in range(first, e)))
    return prefix + "".join(
        _take(k, 1 << (e - 1 - i)) for i, k in enumerate(essential) if i >= first
    )


def _flip(k: int, s: int) -> str:
    """Replace input ``k``'s 0/1 by its complement via empty scratch ``s``."""
    mark = "[" + "-" * (2 * s + 1) + ">" * s + "+" + "<" * s + "]"
    add = "-" * (2 * k + 1) + ">" * k + "+" + "<" * k
    take = "[" + "-" * (2 * k - 1) + ">" * k + "-" + "<" * k + "]"
    return _test(k) + mark + add + _test(s) + take


def _walk(truth_table: str, n: int) -> str | None:
    """Run a state machine in one loop over the input depots, or return None.

    Depot 1 holds the state and depot 2 the next one.  Each pass adds the
    states' count to the index if depot 3 holds a 1, looks the next state up
    and moves every later input down a depot (:func:`_moved_down`).  An input
    not yet read is marked by a unit more, so the loop ends on depot 3 empty:
    n=12 two adjacent ones, 4,970 -> 662 chars.
    Ignored inputs after the last essential one stay in their depots.
    """
    used = essential_inputs(truth_table, n)
    if not used or used[-1] < 2:
        return None
    stop = used[-1] + 1
    found = machine(read_at(truth_table, list(range(stop)), n))
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    first = [moves[b][moves[a][start]] for a in (0, 1) for b in (0, 1)]
    marks = "-" * (3 * stop - 2) + ">>" + ">+" * (stop - 2) + "<" * stop
    body = _add(3, len(answers)) + _looked_up(moves[0] + moves[1], n)
    body += _moved_down(stop)
    return (
        f"{marks}{_add(1, 2)}{_add(2, 1)}{_looked_up(first, n)}"
        f"{_test(3)}[{body}{_test(3)}]{_looked_up([int(bit) for bit in answers], n)}"
    )


def _moved_down(stop: int) -> str:
    """Move depots 4 to ``stop``, 0 to 2 units each, down one in a round trip.

    The way out leaves each a base of 3 and the last the way home more.  From the
    first on, an empty tank takes base and value, drops both a depot lower and
    takes the base's rest back, which is the fuel to the next.
    """
    if stop < 4:
        return ""
    bases = [3] * (stop - 4) + [stop]
    load = "-" * (sum(bases) + 2 * stop - 4)
    out = ">>>" + "".join(">" + "+" * base for base in bases) + "<" * (stop - 4)
    moved = ">>".join(
        "-" * (base + 2) + "<" + "+" * (base + 1) + "-" * (base - 1) for base in bases
    )
    return load + out + moved + "<" * (stop - 1)


def _looked_up(values: Sequence[int], n: int) -> str:
    """Replace the index in depot 1 by ``values[index]``, depot 2 left empty."""
    limit = 2 * n + 3
    out = [_trip_deltas([values[0]])]
    previous = 0
    for index in range(1, len(values)):
        if values[index] == values[index - 1]:
            continue
        groups, tail = divmod(index - previous, limit)
        out.append(_guard_run(limit) * groups)
        if tail:
            out.append(_guard_run(tail))
        out.append(_trip_deltas([values[index] - values[previous]]))
        previous = index
    out.append("]" * previous)
    if previous != len(values) - 1:
        out.append(_DRAIN)
    out.append(f"{_test(2)}[{_INC1}{_test(2)}]")
    return "".join(out)


def lorry(truth_table: str) -> str:
    """Build a Lorry program leaving ``truth_table[row]`` in depot 1.

    The leading two essential inputs may be complemented first: the chain
    stops at the table's last change, so a constant half or quarter moved
    to the top of the index costs nothing.
    """
    n = _validate_truth_table(truth_table)
    essential = [k + 1 for k in essential_inputs(truth_table, n)]
    candidates = []
    for mask in range(1 << min(2, len(essential))):
        flips = [essential[i] for i in range(2) if mask >> i & 1]
        table = truth_table
        for k in flips:
            bit = 1 << (n - k)
            table = "".join(table[row ^ bit] for row in range(len(table)))
        head = "".join(_flip(k, n + 1) for k in flips)
        candidates.append(head + _body(table, n, essential))
    if 0 < len(essential) < 11:
        candidates.append(_body(truth_table, n, essential, reverse=True))
    candidates += _counted(_project(truth_table, n, essential), n, essential)
    candidates += _split(truth_table, n)
    if (walked := _walk(truth_table, n)) is not None:
        candidates.append(walked)
    return min(map(_last_move, candidates), key=len)


def _split(truth_table: str, n: int) -> list[str]:
    """Return the programs that look two halves up in turn.

    A lookup ends with its answer in depot 1, the index's own depot, so the
    second is an ordinary one whose first input is depot 1.  The first half's
    inputs are spent by then
    (:func:`~esolangs.generation.projection.split_tables`).
    """
    programs = []
    for m, bit, rest in split_tables(truth_table, n):
        first = [k + 1 for k in essential_inputs(bit, m)]
        # ``rest``'s input 0 is the bit, its input j is depot ``m + j``.
        later = essential_inputs(rest, n - m + 1)
        second = [m + j if j else 1 for j in later]
        programs.append(
            _stage(_project(bit, m, first), n, first)
            + _stage(_project(rest, n - m + 1, [j + 1 for j in later]), n, second)
        )
    return programs


def _stage(t: list[int], n: int, essential: list[int]) -> str:
    """Return the shortest lookup that leaves later inputs' depots alone.

    The chunked body keeps digits in them, so it is not raced.
    """
    e = len(essential)
    programs = []
    for mask in range(1 << min(2, e)):
        flips = [i for i in range(2) if mask >> i & 1]
        flipped = sum(1 << (e - 1 - i) for i in flips)
        table = [t[index ^ flipped] for index in range(len(t))]
        head = "".join(_flip(essential[i], n + 1) for i in flips)
        programs.append(head + _chain(table, n, _prefix(n, essential)))
    programs.append(_chain(t[::-1], n, _shortest_reversed(n, essential)))
    programs += _counted(t, n, essential)
    return min(programs, key=len)


def _shortest_reversed(n: int, essential: list[int]) -> str:
    """Return the shortest of the inverted index's prefixes."""
    return min(
        (_reversed_prefix(n, essential, m) for m in (0, *range(2, len(essential)))),
        key=len,
    )


#: A final one-unit move to depot 1 need not come home: nothing runs after
#: it, so it takes fuel for ``>`` and ``+`` only, and ``]`` finds the tank
#: empty and leaves (``[->+]`` lacks fuel for ``+``).
_LAST, _LAST_SHORT = "[" + _INC1 + "]", "[-->+]"


def _last_move(program: str) -> str:
    """Shorten a program-ending single move to depot 1."""
    if program.endswith(_LAST):
        return program[: -len(_LAST)] + _LAST_SHORT
    return program


def _project(truth_table: str, n: int, essential: list[int]) -> list[int]:
    """Return the table over the essential inputs, the first most significant."""
    t = []
    for index in range(1 << len(essential)):
        row = 0
        for i, k in enumerate(essential):
            if index >> (len(essential) - 1 - i) & 1:
                row |= 1 << (n - k)
        t.append(int(truth_table[row]))
    return t


def _counted(t: list[int], n: int, essential: list[int]) -> list[str]:
    """Index the table by how many of each interchangeable group are 1.

    Inputs the table cannot tell apart share one unary weight, so a group
    of g is a digit of g + 1 values, not 2^g rows: a symmetric table has
    e + 1.  Another program indexes by the least weights whose sum decides
    the table (:func:`counted_lookups`).
    """
    drain = "".join(_test(k) + "[]" for k in (1, 2) if k <= n and k not in essential)
    programs = []
    projected = WeightedLookup((1,) * len(essential), "".join(map(str, t)))
    for lookup in signed_sums(projected):
        weights, low, answers = lookup
        if essential[0] == 1 and weights[0] < 0:
            # Depot 1 is drained before the start is added, so it cannot subtract.
            low = 1 - len(answers) - low
            weights, answers = tuple(-weight for weight in weights), answers[::-1]
        adds = [
            _add(k, weights[i]) if (k, weights[i]) != (1, 1) else ""
            for i, k in enumerate(essential)
        ]
        if low:
            adds.insert(essential[0] == 1, "-" * (2 - low) + ">" + "+" * -low + "<")
        prefix = drain + "".join(adds)
        programs.append(_chain(list(map(int, answers)), n, prefix))
    return programs


def _guard(count: int, delta: int | None = None) -> str:
    """Withdraw up to ``count`` index units and enter iff all came out.

    On the way, ``delta`` 1 adds the answer unit to depot 2 and 0 takes it
    back; ``+`` at home burns the spare units into depot 0's infinite fuel,
    leaving one unit exactly when the index held ``count``.  The tank peaks
    at ``count`` + 1, + 2 with ``delta`` 0, + 4 with 1.
    """
    if delta is None:
        return "-->" + "-" * count + "<" + "+" * (count - 1) + "["
    fuel, op = ("-----", "+") if delta else ("---", "-")
    return fuel + ">" + "-" * count + ">" + op + "<<" + "+" * (count - 1) + "["


def _guard_run(count: int) -> str:
    """Withdraw up to count index units, then test all of them at home."""
    return "-->" + "-" * count + "<" + "[" * count


def _inc(d: int) -> str:
    """Add one to depot ``d`` from home with an empty tank."""
    return "-" * (2 * d + 1) + ">" * d + "+" + "<" * d


def _drain_all(d: int) -> str:
    """Empty depot ``d`` completely from home with an empty tank."""
    t = _test(d)
    return t + "[" + t + "]"


def _trip_deltas(deltas: list[int], base_depot: int = 2) -> str:
    """Apply ``deltas[m]`` to ``base_depot + m`` in one round trip from home."""
    last = max((m for m, d in enumerate(deltas) if d != 0), default=-1)
    if last < 0:
        return ""
    max_d = base_depot + last
    ops: list[str] = []
    tank = min_tank = 0
    for step in range(1, max_d + 1):
        ops.append(">")
        tank -= 1
        min_tank = min(min_tank, tank)
        m = step - base_depot
        if m >= 0:
            d = deltas[m]
            if d > 0:
                ops.append("+" * d)
                tank -= d
                min_tank = min(min_tank, tank)
            elif d < 0:
                ops.append("-" * (-d))
                tank += -d
    ops.append("<" * max_d)
    tank -= max_d
    min_tank = min(min_tank, tank)
    fuel = -min_tank
    burn = "[]" if fuel + tank > 0 else ""
    return "-" * fuel + "".join(ops) + burn


def _widths(inputs: int) -> tuple[int, int]:
    """Return a chunk's index bits and its four-row digits.

    The cap keeps the depots, and so the workspace, polynomial in n.
    """
    bits = min(6, (inputs + 5) // 3)
    return bits, 1 << (bits - 2)


def _levels(digits: list[int]) -> list[int]:
    """Choose a level for each digit, moving least in all.

    A digit is its level's Gray code modulo 16, so it has at most two levels.
    """
    states = {0: 0}
    back = []
    for digit in digits:
        following = {}
        origin = {}
        for level in range(_LEVEL[digit], TOP_LEVEL + 1, 16):
            following[level], origin[level] = min(
                (cost + abs(level - before), before) for before, cost in states.items()
            )
        states = following
        back.append(origin)
    level = min(states, key=lambda at: (states[at], at))
    path = []
    for origin in reversed(back):
        path.append(level)
        level = origin[level]
    return path[::-1]


def _load(k: int, d: int, w: int) -> str:
    """Add ``w`` times input ``k`` to depot ``d``."""
    inner = "-" * (2 * d + w) + ">" * d + "+" * w + "<" * d
    return _test(k) + "[" + inner + "]"


def _shift(count: int, first: int, last: int) -> str:
    """Drop the first of the depots ``count`` times, moving the others down."""
    moves = "".join(
        _test(k) + "[" + _inc(k - 1) + _test(k) + "]"
        for k in range(first + 1, last + 1)
    )
    return _test(count) + "[" + _drain_all(first) + moves + _test(count) + "]"


def _body_chunked(t: list[int], n: int, essential: list[int]) -> str:
    """Keep the row's chunk as four-row digits in depots, then pick the bit."""
    b, digits = _widths(len(essential))
    h = len(essential) - b
    # Digits take depots 2 on, which hold inputs tested by then or ignored.
    last = digits + 1
    which = max(n + 1, last + 1)
    offset = which + 1

    code = [_prefix(n, essential[:h])]
    for i, k in enumerate(essential[h:]):
        code.append(
            _load(k, which, 1 << (b - 3 - i))
            if i < b - 2
            else _load(k, offset, 1 << (b - 1 - i))
        )
    # An ignored input's depot keeps its 0/1 unless drained: inside the
    # digit depots it would add to a digit.  The decoder's bits reach 6.
    ignored = set(range(2, max(last, 6) + 1)) - set(essential)
    code.extend(_drain_all(k) for k in sorted(ignored) if k <= n)

    chunks = list(
        zip(
            *(
                _levels(
                    [
                        sum(t[at + bit] << bit for bit in range(4))
                        for at in range(4 * digit, len(t), 4 * digits)
                    ]
                )
                for digit in range(digits)
            ),
            strict=True,
        )
    )
    code.append(_trip_deltas(list(chunks[0])))
    limit = 2 * n + 3
    previous = 0
    for c in range(1, len(chunks)):
        if chunks[c] == chunks[c - 1]:
            continue
        groups, tail = divmod(c - previous, limit)
        code.append(_guard_run(limit) * groups)
        if tail:
            code.append(_guard_run(tail))
        code.append(
            _trip_deltas(
                [
                    new - old
                    for old, new in zip(chunks[previous], chunks[c], strict=True)
                ]
            )
        )
        previous = c
    code.append("]" * previous)
    if previous != len(chunks) - 1:
        code.append(_DRAIN)

    # The wanted digit's level moves to depot 2; counting it off flips one bit
    # of depots 3..6 at a time, and the wanted bit moves to depot 3.
    code.append(_shift(which, 2, last))
    code.extend(_drain_all(k) for k in range(3, min(last, 6) + 1))
    top = max(map(max, chunks))
    for level in range(1, top + 1):
        flipped = _gray(level) ^ _gray(level - 1)
        sign = 1 if _gray(level) & flipped else -1
        code.append(_test(2) + "[")
        code.append(_trip_deltas([sign * (flipped >> bit & 1) for bit in range(4)], 3))
    code.append("]" * top)
    code.append(_shift(offset, 3, 6))
    code.append(_test(3) + "[" + _INC1 + "]")
    return "".join(code)


def _body(
    truth_table: str, n: int, essential: list[int], *, reverse: bool = False
) -> str:
    """Return the index prefix and lookup chain for ``truth_table``.

    ``reverse`` builds the index read inverted and chains the table backwards,
    so AND's one change is row 0, not the last ([ablations.reversed_index]).
    """
    t = _project(truth_table, n, essential)
    if reverse:
        t.reverse()
        return _chain(t, n, _shortest_reversed(n, essential))
    if len(essential) >= 11:
        return _body_chunked(t, n, essential)
    # Below e = 9 the chunks never won ([ablations.chunks_from_nine_20261217]).
    chunked = _body_chunked(t, n, essential) if len(essential) >= 9 else None
    plain = _chain(t, n, _prefix(n, essential))
    return plain if chunked is None or len(plain) <= len(chunked) else chunked


def _chain(t: list[int], n: int, prefix: str) -> str:
    """Return ``prefix`` then the guard chain leaving ``t[index]`` in depot 1."""
    changes = [0, *(j for j in range(1, len(t)) if t[j] != t[j - 1])]
    last = changes[-1]
    # The guard peaks at count + 1 before returning home. Cap it by the
    # smaller of the unary prefix's largest arm and Horner's return.
    limit = min((1 << (n - 1)) + 1, 2 * n + 3)
    chain = []
    # The answer change for index ``before`` rides the first trip testing
    # past it: that trip runs only once ``before`` passed, so a failed test
    # leaves exactly t[before].  The last change applies after its test.
    pending = t[0] or None
    guards = 0
    for before, after in pairwise(changes):
        # The change's fuel and unit ride the tank: hold its peak to the
        # plain guard's limit + 1 (the tank's 5 covers one unit).
        cap = limit if pending is None else max(1, limit - 1 - 2 * pending)
        first = min(cap, after - before)
        groups, tail = divmod(after - before - first, limit)
        chain.append(_guard(first, pending) + _guard(limit) * groups)
        if tail:
            chain.append(_guard(tail))
        guards += 1 + groups + (tail > 0)
        pending = t[after]
    if pending is not None:
        chain.append(_INC2 if pending else _DEC2)
    chain.append("]" * guards)
    # A chain reaching the last index leaves the index at 0 already.
    drain = "" if last == len(t) - 1 else _DRAIN
    return prefix + "".join(chain) + drain + _test(2) + "[" + _INC1 + "]"


def lorry_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return lorry(request.table)
