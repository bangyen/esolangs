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
from eight essential inputs the table may be stored by chunks
(:func:`_chunked`), over every input too where some are ignored.

Size:
    2^(n+1) characters of weights and at most 12 a row, or from e = 8 chunks of 16
    to 64 rows: a chunk is digits of two rows, and each trip writes the next one
    on its way across, on fuel the digits held; n=4 parity: 132 chars;
    n=10 random 1847: 2,636 chars; n=12 random 1847: 7,460 chars.
    Steps: O(T).

Decisions:
    A decision tree refuelling at a staged hub was about 20 times larger.
    Every depot but depot 1 ends empty, so a program's dump takes one value an
    answer: the ignored inputs are drained in one trip first (:func:`_cleared`),
    and the chunked route drains its digits last (:func:`_drained`).  Tried: a
    trip a depot, as long for one depot and longer for more; one loop a depot
    for the digits, 300 chars at n=8 against 58 for one loop over all.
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
from esolangs.runtime._linked_stack import Stack, values
from esolangs.runtime._program import Program

#: From home with an empty tank: add one to depot 1 / depot 2, take one
#: from depot 2. Each returns home with the tank empty.
_INC1, _INC2, _DEC2 = "--->+<", "----->>+<<", "---->>-<<+"
#: The last command: move one unit to depot 1.  Nothing runs after it, so it
#: takes fuel for ``>`` and ``+`` only, and ``]`` finds the tank empty.
_LAST = "[-->+]"
#: A loop at home emptying depot 1 one unit per pass.
_DRAIN = "-[-->-<]"
#: Tank levels a trip is planned over; twice as many save nothing.
_TANK = 12
#: Fewest essential inputs whose table is also stored by chunks.
_CHUNKED = 8
#: The chunks are also built on every input where some are ignored.
_EVERY_INPUT = True


def _test(k: int) -> str:
    """Leave exactly depot ``k``'s 0/1 value in the tank, back at depot 0."""
    return "-" * (2 * k) + ">" * k + "-" + "<" * k


def _cleared(depots: Sequence[int]) -> str:
    """Empty the input ``depots`` in one trip from home, back with the tank empty.

    The trip's fuel is exactly its moves, so the tank comes home holding the
    depots' units, and ``[]`` burns them all: no input is left in a depot.
    """
    if not depots:
        return ""
    last = max(depots)
    out = "".join(">" + "-" * (depot in depots) for depot in range(1, last + 1))
    return "-" * (2 * last) + out + "<" * last + "[]"


def _drained(first: int, last: int) -> str:
    """Empty depots ``first`` to ``last`` from home, a unit from each a trip.

    A trip's fuel is exactly its moves, so the tank comes home holding the
    units it took: ``]`` goes round again while it took any, and ``[]`` burns
    the rest first.  It ends at home with the tank empty.
    """
    trip = ">" * first + "->" * (last - first) + "-"
    return "-[[]" + "-" * (2 * last) + trip + "<" * last + "]"


def _add(k: int, w: int) -> str:
    """Add ``w`` times input ``k`` to depot 1 (``k == 1`` drains it first)."""
    if w < 0:
        return _test(k) + "[-->" + "-" * -w + "<" + "+" * -w + "]"
    return _test(k) + "[" + "-" * (w + 2) + ">" + "+" * w + "<" + "]"


def _index(n: int, essential: list[int], weights: Sequence[int], low: int = 0) -> str:
    """Leave the set inputs' summed weights less ``low`` in depot 1, depot 2 empty.

    An ignored input would corrupt the index or the answer in depot 1 or 2, and
    left in a later depot would show in the dump: every one is drained first.
    """
    drains = [_cleared([k for k in range(1, n + 1) if k not in essential])]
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
    n=12 two adjacent ones, 4,970 -> 662 chars (2026-12-26).
    Ignored inputs after the last essential one are drained first.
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
    body += _moved_down(4, stop)
    return (
        f"{_cleared(range(stop + 1, n + 1))}{marks}"
        f"{_add(1, 2)}{_add(2, 1)}{_looked_up(first, n)}"
        f"{_test(3)}[{body}{_test(3)}]{_looked_up([int(bit) for bit in answers], n)}"
    )


def _moved_down(first: int, stop: int, most: int = 2) -> str:
    """Move depots ``first`` to ``stop``, 0 to ``most`` units each, down one.

    The way out leaves each a base of 3 and the last the way home more.  From the
    first on, an empty tank takes base and value, drops both a depot lower and
    takes the base's rest back, which is the fuel to the next.
    """
    if stop < first:
        return ""
    bases = [3] * (stop - first) + [stop]
    load = "-" * (sum(bases) + 2 * stop - first)
    out = ">" * (first - 1) + "".join(">" + "+" * base for base in bases)
    moved = ">>".join(
        "-" * (base + most) + "<" + "+" * (base + most - 1) + "-" * (base - 1)
        for base in bases
    )
    return load + out + "<" * (stop - first) + moved + "<" * (stop - 1)


def _looked_up(values: Sequence[int], n: int) -> str:
    """Replace the index in depot 1 by ``values[index]``, depot 2 left empty."""
    limit = 2 * n + 3
    out = [_trip_deltas([values[0]])]
    previous = 0
    for index in _changes(values):
        groups, tail = divmod(index - previous, limit)
        out.append(_guard_run(limit) * groups)
        if tail:
            out.append(_guard_run(tail))
        out.append(_trip_deltas([values[index] - values[previous]]))
        previous = index
    out.append("]" * previous)
    if previous != len(values) - 1:
        out.append(_DRAIN)
    return "".join(out) + f"{_test(2)}[{_INC1}{_test(2)}]"


def lorry(truth_table: str) -> str:
    """Build a Lorry program leaving ``truth_table[row]`` in depot 1."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    essential = [k + 1 for k in kept]
    table = read_at(truth_table, kept, n)
    programs = [_chain(table, n, _rows(n, essential))]
    # Chunks over every input may beat any program over fewer (n=8, one ignored).
    readings = [kept, list(range(n))] if _EVERY_INPUT and len(kept) < n else [kept]
    for inputs in readings:
        if len(inputs) >= _CHUNKED:
            read = read_at(truth_table, inputs, n)
            programs.append(_chunked(read, n, [k + 1 for k in inputs]))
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


def _one_way(changes: Sequence[int], after: int) -> tuple[str, tuple[int, ...]]:
    """Step right once a change, making it there mod 4, then ``after`` times more.

    A change c is c units more or 4 - c fewer.  The tank starts with one unit and ends
    empty, so what is withdrawn is the fuel of the steps after it: the way with the
    fewest characters.  Also returns the units moved.  Called for the way left, too,
    mirrored.
    """
    # The fewest characters to each tank, and the last move with those before.
    tanks: dict[int, tuple[int, Stack[int]]] = {1: (0, None)}
    for change in changes:
        reached: dict[int, tuple[int, Stack[int]]] = {}
        for tank, (cost, before) in tanks.items():
            for move in (change, change - 4):
                left = tank - 1 - move
                spent = cost + abs(move)
                if (
                    tank
                    and 0 <= left < _TANK + after
                    and (left not in reached or spent < reached[left][0])
                ):
                    reached[left] = spent, (move, before)
        tanks = reached
    enough = [tank for tank in tanks if tank >= after]
    left = min(enough, key=lambda tank: (tanks[tank][0] + 2 * (tank > after), tank))
    moves = values(tanks[left][1])
    steps = "".join(">" + ("+" if move > 0 else "-") * abs(move) for move in moves)
    return steps + ">" * after + ("[]" if left > after else ""), moves


_MIRROR = str.maketrans("<>", "><")


def _reduced(limit: int) -> str:
    """Take fours off the depot under an empty tank until it holds under ``limit``."""
    test = "-" * limit + "+" * (limit - 1)
    return f"{test}[---[]{test}]"


def _moved(source: int, units: Sequence[int], first: int) -> str:
    """Empty depot ``source``: each unit adds ``units`` to the depots from ``first``."""
    test = _test(source)
    return f"{test}[{_trip_deltas(units, first)}{test}]"


#: Pieces of :func:`_chunked`, each a base change switched for the audit.  The second
#: low input rides the stock loop (:data:`_SECOND_RIDES`); the answer is a threshold of
#: the level, written in place (:data:`_THRESHOLD`, needs the first); the low index
#: stays in depot 1, which the pick then walks from (:data:`_WHICH_HOME`).
_SECOND_RIDES = True
_THRESHOLD = True
_WHICH_HOME = True
#: Two rows' level, 0 to 3, by the pair of answers it stands for.  Shipped before the
#: second input rode the stock loop: the first row answers 1 at 1 and 2, the second at 2
#: and 3 (a level less the second row's 1 reads the first).
_LEVELS = ("00", "10", "11", "01")
#: With the second input on the stock loop, a 1 moves every level read by ``units``,
#: so the labels go by ``units`` mod 4 (odd): a level's first row is read at it, its
#: second at it moved.
_RIDING = {1: ("01", "11", "10", "00"), 3: ("00", "10", "11", "01")}
#: The same, read as a threshold: a level of 2 or more answers 1.
_THRESHOLDS = {1: ("00", "01", "11", "10"), 3: ("01", "00", "10", "11")}
#: The stock passes' units tried in each class: the cheapest fuel lies in these.
_UNITS: dict[int, tuple[int, ...]] = {1: (1, 5), 3: (3, 7)}


def _trips(
    levels: Sequence[int], digits: int, first: int, starts: tuple[int, int], end: int
) -> tuple[list[list[int]], list[str], int]:
    """Return the chunks, the trips turning each into the next, and the lowest held.

    ``end`` is the depot the even trips start from, depot 1 or 2: from depot 2 its
    test takes two units and gives two back.
    """
    chunks = [list(levels[at : at + digits]) for at in range(0, len(levels), digits)]
    trips = []
    held = [0] * digits
    lowest = 0
    for at, (old, new) in enumerate(pairwise(chunks)):
        changes = [(b - a) % 4 for a, b in zip(old, new, strict=True)]
        if at % 2 == 0:
            trip, moves = _one_way(changes, 1)
            trip = ">" * (first - 1 - end) + trip
        else:
            trip, moves = _one_way(changes[::-1], first - end)
            trip, moves = trip.translate(_MIRROR), moves[::-1]
        if end == 2 and at % 2 == 0:
            trips.append("-" * (starts[0] + 2) + "++[" + trip)
        else:
            trips.append("-" * (starts[at % 2] + 1) + "+[" + trip)
        held = [old + move for old, move in zip(held, moves, strict=True)]
        lowest = min(lowest, *held)
    return chunks, trips, lowest


def _chunked(table: str, n: int, essential: list[int]) -> str:
    """Keep the row's chunk as two-row digits in depots, then pick the bit.

    Each trip turns the digits into the next chunk's and ends at the other end.  An
    index of ``i`` is ``i`` trips, and either end holds the units that start its half
    of them and one more: a trip's test takes its units and puts one back, so the end
    left without a trip still has fuel to go home.  Digits count mod 4 over a reserve,
    whose units fuel the rest of a trip.  The second low input's test opens the stock
    loop, so a 1 runs one pass more and shifts every level read by ``units``.
    """
    rides = _SECOND_RIDES
    threshold = rides and _THRESHOLD
    home_which = _WHICH_HOME
    end = 2 if home_which else 1
    # The cap keeps the depots, and so the workspace, polynomial in n.
    b = min(6, (len(essential) + 5) // 3)
    digits = 1 << (b - 1)
    *high, odd = essential[:-b]
    *low, second = essential[-b:]
    # No depot past the digits may still hold an input.
    far = max(n, digits + end) + 1
    first = far - digits
    which, offset = (1, far + 1) if home_which else (far + 1, far + 2)
    # A trip from the near end crosses the depots without a digit on its own fuel.
    starts = first - end + 1, 2

    code = [_cleared([k for k in range(1, n + 1) if k not in essential])]
    # Half the index in depot 1, then as units at the far end and through depot 2.
    code += [_add(k, 1 << len(high) - at) for at, k in enumerate(high, 1)]
    if home_which:
        code.append(_moved(1, [starts[0], *[0] * (far - 3), starts[1]], 2))
        code += [_add(k, 1 << len(low) - at) for at, k in enumerate(low, 1)]
        w = starts[0]
        code.append(_test(odd) + "[" + "-" * (w + 4) + ">>" + "+" * w + "<<" + "]")
    else:
        code.append(_moved(1, [1, *[0] * (far - 3), starts[1]], 2))
        code += [_add(k, 1 << len(low) - at) for at, k in enumerate(low, 1)]
        code.append(_moved(1, [1], which) + _moved(2, [starts[0]], 1))
        code.append(_add(odd, starts[0]))
    if not rides:
        code.append(f"{_test(second)}[{_trip_deltas([1], offset)}]")

    # A digit read holds enough for the way home from the last one, and before that
    # the last may give the fuel for that way, in fours.
    limit = far + 4
    home = (far + 2) // 4 * 4
    if rides:
        classes = _THRESHOLDS if threshold else _RIDING
        tried = _UNITS
    else:
        classes, tried = {0: _LEVELS}, {0: tuple(range(1, 9))}
    # The passes that stock the digits: the tank, empty here, counts them, as a
    # pass's trip spends exactly the fuel it takes from depot 0.
    stocks = []
    for kind, labels in classes.items():
        levels = [labels.index(table[at : at + 2]) for at in range(0, len(table), 2)]
        chunks, trips, lowest = _trips(levels, digits, first, starts, end)
        for units in tried[kind]:
            times = -((lowest - limit - home + 4) // units)
            # A digit answers for the level it holds past its own depot, less one.
            base = 1 - units * times
            begin = [(lv + base + at) % 4 for at, lv in enumerate(chunks[0], first)]
            if rides:
                k = second
                head = "-" * (2 * k + times) + ">" * k + "-" + "<" * k
            else:
                head = "-" * times
            stock = f"{head}[{_trip_deltas([units] * digits, first)}]"
            if home_which:
                stock += _trip_deltas([2, *[0] * (first - 3), *begin, 1], 2) + "-->>"
            else:
                stock += _trip_deltas([1, *[0] * (first - 2), *begin, 1], 1) + "->"
            stocks.append(stock + "".join(trips) + "]" * len(trips))
    code.append(min(stocks, key=len))

    # Home from either end, on the last digit's units or depot 0's; the tank takes
    # the wanted digit's index and gives out at its depot.
    if home_which:
        code.append("--<<" + "-" * home + "<" * (far - 1) + "[]")
        code.append(
            "-" * (2 + first) + ">" + "-" * (digits - 1) + "<" + ">" * (far - 1)
        )
    else:
        code.append("-<" + "-" * home + "<" * (far - 1) + "[]" + _test(1) + "[]")
        code.append("-" * (2 * which + first) + ">" * which)
        code.append("-" * (digits - 1) + "<" * which + ">" * (far - 1))
    # Its units come home less a unit a depot, and leave the level in depot 1.
    code.append(_reduced(limit) + "-" * (limit - 1) + "<" * (far - 1))
    code.append("->" + "+" * (limit - 3) + _reduced(5) + "-<")
    if threshold:
        # Two units or more in depot 1 answer 1, left there; the digits and the
        # rest are drained, so only depot 1 differs between rows.
        code.append("-->--<+[--->-+<[]]" + _drained(2, far))
        return "".join(code)
    # Depot 2 may have held a digit; the other digits are drained too.
    code.append(f"{_test(2)}[{_test(2)}]" + _drained(3, far))
    if not rides:
        # A level less the second row's 1 answers 1 at 1 and 2.
        code.append(f"{_test(offset)}[-->-<[]]")
    unit = _test(1)
    code.append(f"{unit}[{_INC2}{unit}[{unit}[{_DEC2}]]]{_test(2)}{_LAST}")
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
