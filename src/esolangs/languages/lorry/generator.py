"""Lorry Boolean program generator: a unary row-index lookup run from depot 0.

Depot 0's fuel is infinite, so every test starts and ends there: ``'-'*2k``
then ``'>'*k``, ``-``, ``'<'*k`` leaves exactly ``x_k`` in the tank back
home, and ``[`` enters iff it is 1 with the tank empty again.  Each
essential input adds its unary weight to the row index in depot 1.  Bounded
guards withdraw consecutive unchanged rows in one visit, returning home to
test the withdrawn units.  Each change adjusts the answer in depot 2 by
``t[j] - t[j-1]`` on the next guard's trip; depot 1 is then drained
(unless the chain reached the last index) and the answer moved there.
Where a weighted count of the inputs decides the answer, the index is that
count (:func:`_counted`).

Small machines run as one loop over the input depots (:func:`_walk`), and
from nine essential inputs the table may be stored by chunks
(:func:`_chunked`).

Size:
    2^(n+1) characters of weights and at most 12 a row, or chunks of 16 to
    64 rows from e = 9, at most 4 a row: a chunk is digits of four rows,
    each a depot's Gray level; n=4 parity: 132 chars; n=10 random 1847:
    5,035 chars; n=12 random 1847: 14,130 chars.
    Steps: O(T); the chunks' decoder takes up to 200,000.

Decisions:
    A decision tree refuelling at a staged hub was about 20 times larger.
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
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: From home with an empty tank: add one to depot 1 / depot 2, take one
#: from depot 2. Each returns home with the tank empty.
_INC1, _INC2, _DEC2 = "--->+<", "----->>+<<", "---->>-<<+"
#: The last command: move one unit to depot 1.  Nothing runs after it, so it
#: takes fuel for ``>`` and ``+`` only, and ``]`` finds the tank empty.
_LAST = "[-->+]"
#: A loop at home emptying depot 1 one unit per pass.
_DRAIN = "-[-->-<]"
#: Fewest essential inputs whose table is also stored by chunks.
_CHUNKED = 9


def _gray(level: int) -> int:
    """Return the digit a level stands for: neighbours differ in one bit."""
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


def _index(n: int, essential: list[int], weights: Sequence[int], low: int = 0) -> str:
    """Leave the set inputs' summed weights less ``low`` in depot 1, depot 2 empty.

    An ignored input in depot 1 or 2 would corrupt the index or the answer:
    it is drained into the tank and burned with ``[]``.
    """
    drains = [_test(k) + "[]" for k in (1, 2) if k <= n and k not in essential]
    adds = [
        _add(k, weight) if (k, weight) != (1, 1) else ""
        for k, weight in zip(essential, weights, strict=True)
    ]
    if low:
        start = "-" * (2 - low) + ">" + "+" * -low + "<"
        adds.insert(essential[0] == 1, start)
    return "".join(drains + adds)


def _rows(n: int, essential: list[int]) -> str:
    """Leave the essential inputs' row index in depot 1."""
    e = len(essential)
    return _index(n, essential, [1 << (e - 1 - i) for i in range(e)])


def _changes(values: Sequence[object]) -> list[int]:
    """Return the indexes past 0 whose value is not the one before."""
    return [i for i, (old, new) in enumerate(pairwise(values), 1) if old != new]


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
    moved = f"{_test(2)}[{_INC1}{_test(2)}]"
    return _spread([(value,) for value in values], n) + moved


def _spread(values: Sequence[tuple[int, ...]], n: int) -> str:
    """Drain depot 1's index, leaving ``values[index]`` in depots 2 on."""
    limit = 2 * n + 3
    out = [_trip_deltas(values[0])]
    previous = 0
    for index in _changes(values):
        groups, tail = divmod(index - previous, limit)
        out.append(_guard_run(limit) * groups)
        if tail:
            out.append(_guard_run(tail))
        moved = zip(values[previous], values[index], strict=True)
        out.append(_trip_deltas([new - old for old, new in moved]))
        previous = index
    out.append("]" * previous)
    if previous != len(values) - 1:
        out.append(_DRAIN)
    return "".join(out)


def lorry(truth_table: str) -> str:
    """Build a Lorry program leaving ``truth_table[row]`` in depot 1."""
    n = _validate_truth_table(truth_table)
    essential = [k + 1 for k in essential_inputs(truth_table, n)]
    table = read_at(truth_table, [k - 1 for k in essential], n)
    programs = [_chain(table, n, _rows(n, essential))]
    if len(essential) >= _CHUNKED:
        programs.append(_chunked(table, n, essential))
    programs += _counted(table, n, essential)
    if (walked := _walk(truth_table, n)) is not None:
        programs.append(walked)
    return min(programs, key=len)


def _counted(table: str, n: int, essential: list[int]) -> list[str]:
    """Return the programs indexing by the set inputs' summed weights.

    Interchangeable inputs share one weight, so a group of g is a digit of
    g + 1 values, not 2^g rows (n=8 parity: 2,770 -> 320 chars).
    """
    programs = []
    projected = WeightedLookup((1,) * len(essential), table)
    for found in signed_sums(projected):
        weights, low, answers = found
        if essential[0] == 1 and weights[0] < 0:
            # Depot 1 is drained before the start is added, so it cannot subtract.
            low = 1 - len(answers) - low
            weights, answers = tuple(-weight for weight in weights), answers[::-1]
        programs.append(_chain(answers, n, _index(n, essential, weights, low)))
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


def _trip_deltas(deltas: Sequence[int], base_depot: int = 2) -> str:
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


def _chunked(table: str, n: int, essential: list[int]) -> str:
    """Keep the row's chunk as four-row digits in depots, then pick the bit."""
    b, digits = _widths(len(essential))
    h = len(essential) - b
    # Digits take depots 2 on, which hold inputs tested by then or ignored.
    last = digits + 1
    which = max(n + 1, last + 1)
    offset = which + 1

    code = [_rows(n, essential[:h])]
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

    levels = [
        _LEVEL[int(table[at : at + 4][::-1], 2)] for at in range(0, len(table), 4)
    ]
    chunks = [tuple(levels[at : at + digits]) for at in range(0, len(levels), digits)]
    code.append(_spread(chunks, n))

    # The wanted digit's level moves to depot 2; counting it off flips one bit
    # of depots 3..6 at a time, and the wanted bit moves to depot 3.
    code.append(_shift(which, 2, last))
    code.extend(_drain_all(k) for k in range(3, min(last, 6) + 1))
    top = max(levels)
    for level in range(1, top + 1):
        flipped = _gray(level) ^ _gray(level - 1)
        sign = 1 if _gray(level) & flipped else -1
        code.append(_test(2) + "[")
        code.append(_trip_deltas([sign * (flipped >> bit & 1) for bit in range(4)], 3))
    code.append("]" * top)
    code.append(_shift(offset, 3, 6))
    code.append(_test(3) + _LAST)
    return "".join(code)


def _chain(table: str, n: int, prefix: str) -> str:
    """Return ``prefix`` then the guard chain leaving ``t[index]`` in depot 1."""
    t = [int(bit) for bit in table]
    changes = [0, *_changes(t)]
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
        pending = t[after] if t[after] != t[before] else None
    if pending is not None:
        chain.append(_INC2 if pending else _DEC2)
    chain.append("]" * guards)
    # A chain reaching the last index leaves the index at 0 already.
    drain = "" if changes[-1] == len(t) - 1 else _DRAIN
    return prefix + "".join(chain) + drain + _test(2) + _LAST


def lorry_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return lorry(request.table)
