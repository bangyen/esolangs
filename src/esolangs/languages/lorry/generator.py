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
(n=8 parity 2,770 to 320 chars).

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

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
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
    counted = _counted(_project(truth_table, n, essential), n, essential)
    if counted is not None:
        candidates.append(counted)
    return min(map(_last_move, candidates), key=len)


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


def _counted(t: list[int], n: int, essential: list[int]) -> str | None:
    """Index the table by how many of each interchangeable group are 1.

    Inputs the table cannot tell apart share one unary weight, so a group
    of g is a digit of g + 1 values, not 2^g rows: a symmetric table has
    e + 1.  None when no two inputs interchange.
    """
    e = len(essential)
    full = (1 << (1 << e)) - 1
    packed = sum(bit << index for index, bit in enumerate(t))

    def zero(p: int) -> int:
        """Return the rows whose index bit ``p`` is 0."""
        return ((1 << (1 << p)) - 1) * (full // ((1 << (2 << p)) - 1))

    # Swapping two inputs moves a row with bits (1, 0) onto (0, 1).
    group = list(range(e))
    for i in range(e):
        for j in range(i):
            p, q = e - 1 - j, e - 1 - i
            rows = zero(p) & ~zero(q)
            if not ((packed >> ((1 << p) - (1 << q))) ^ packed) & rows:
                group[i] = group[j]
                break
    sizes = [group.count(g) for g in range(e)]
    if max(sizes, default=1) < 2:
        return None
    weights, span = [0] * e, 1
    for g in reversed(range(e)):
        if sizes[g]:
            weights[g], span = span, span * (sizes[g] + 1)
    table = [0] * span
    at = [0] * len(t)
    for index in range(1, len(t)):
        low = index & -index
        at[index] = at[index ^ low] + weights[group[e - low.bit_length()]]
        table[at[index]] = t[index]
    table[0] = t[0]
    prefix = "".join(_test(k) + "[]" for k in (1, 2) if k <= n and k not in essential)
    prefix += "".join(
        _add(k, weights[group[i]])
        for i, k in enumerate(essential)
        if (k, weights[group[i]]) != (1, 1)
    )
    return _chain(table, n, prefix)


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
        prefix = min(
            (_reversed_prefix(n, essential, m) for m in (0, *range(2, len(essential)))),
            key=len,
        )
        return _chain(t, n, prefix)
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
