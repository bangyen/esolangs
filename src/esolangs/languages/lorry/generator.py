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

Size:
    O(n^2) prefix plus at most 12 chars per row (below e = 11), or a
    chunked lookup in 3-bit depots from e = 11, raced from e = 9: 8-bit
    chunks below e = 11, 16-bit from it; n=4 parity: 251 chars; n=10
    random 1847: 6,438 chars; n=12 random
    1847: 17,362 chars (11.0x, cut from 41,968); n=16 zero first half:
    132k chars against 260k random.
    Steps: O(T), about 16 a row for the index trips once the scratch is
    depot 2.

Decisions:
    The index split is the closed-form cheapest: all-unary weights cost
    2^(n+1) chars but no loop, each Horner stage 12d+35+4k for scratch d,
    so unary wins through n = 7. At n = 8 random 1847: 2,310 chars.  Depot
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
#: A loop at home emptying depot 1 one unit per pass.
_DRAIN = "-[-->-<]"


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
    return min(candidates, key=len)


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


def _copy_to(src: int, dst: int) -> str:
    """Overwrite ``dst`` with ``src``, draining ``src`` in the process."""
    return _drain_all(dst) + _test(src) + "[" + _inc(dst) + _test(src) + "]"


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


def _body_chunked(t: list[int], n: int, essential: list[int]) -> str:
    """Pack 2^b-row chunks into 3-bit depots and decode via the low b bits."""
    # Eight-row chunks below 11 essential inputs, sixteen from 11: n=9 random
    # 5,395 -> 4,342 chars, n=10 7,277 -> 6,519; at n=11..13 b = 4 is least.
    kbits = 3
    b = 3 if len(essential) < 11 else 4
    h = len(essential) - b
    block = 1 << b
    digits_per_chunk = (block + kbits - 1) // kbits  # depots 2..4 or 2..7
    # Depots 2..7 hold only inputs already tested (emptied) or ignored ones.
    d_low = max(n + 1, digits_per_chunk + 2)
    d_tmp, d_rem = d_low + 1, d_low + 2

    code = [_prefix(n, essential[:h])]
    for i, k in enumerate(essential[h:]):
        w = 1 << (b - 1 - i)
        code.append(
            _test(k)
            + "["
            + "-" * (2 * d_low + w)
            + ">" * d_low
            + "+" * w
            + "<" * d_low
            + "]"
        )

    # An ignored input's depot keeps its 0/1 unless drained: inside the
    # digit depots it would add to a digit (179/4096 rows wrong at n=12).
    ignored = set(range(2, 2 + digits_per_chunk)) - set(essential)
    code.extend(_drain_all(k) for k in sorted(ignored) if k <= n)

    num_chunks = 1 << h
    all_digs = [
        [
            sum(
                t[c * block + m * kbits + bit] << bit
                for bit in range(kbits)
                if m * kbits + bit < block
            )
            for m in range(digits_per_chunk)
        ]
        for c in range(num_chunks)
    ]
    code.append(_trip_deltas(all_digs[0]))
    changes = [c for c in range(1, num_chunks) if all_digs[c] != all_digs[c - 1]]
    limit = 2 * n + 3
    chunk_guard = _guard_run(limit)
    prev_c = 0
    for c in changes:
        groups, tail = divmod(c - prev_c, limit)
        if groups:
            code.append(chunk_guard * groups)
        if tail:
            code.append(_guard_run(tail))
        code.append(
            _trip_deltas(
                [all_digs[c][m] - all_digs[prev_c][m] for m in range(digits_per_chunk)]
            )
        )
        prev_c = c
    code.append("]" * prev_c)
    if prev_c != num_chunks - 1:
        code.append(_DRAIN)

    # Select digit d_low // 3 -> d_tmp and bit offset d_low % 3 -> d_rem.
    code.append(_copy_to(2, d_tmp))
    for r in range(1, block):
        code.append(_test(d_low) + "[")
        if r % kbits == 0:
            code.append(_copy_to(2 + r // kbits, d_tmp))
            code.append(_drain_all(d_rem))
        else:
            code.append(_inc(d_rem))
    code.append("]" * (block - 1))

    # Expand 3-bit d_tmp into depots 2..4, then select d_rem into depot 1.
    code.extend(_drain_all(2 + j) for j in range(kbits))
    for val in range(1, 1 << kbits):
        code.append(_test(d_tmp) + "[")
        code.append(
            _trip_deltas(
                [((val >> j) & 1) - (((val - 1) >> j) & 1) for j in range(kbits)]
            )
        )
    code.append("]" * ((1 << kbits) - 1))

    code.append(_test(2) + "[" + _INC1 + "]")
    code.extend(
        _test(d_rem) + "[" + _DRAIN + _test(2 + j) + "[" + _INC1 + "]"
        for j in range(1, kbits)
    )
    code.append("]" * (kbits - 1))
    return "".join(code)


def _body(truth_table: str, n: int, essential: list[int]) -> str:
    """Return the index prefix and lookup chain for ``truth_table``."""
    # The table over the essential inputs, first essential most significant.
    t = []
    for index in range(1 << len(essential)):
        row = 0
        for i, k in enumerate(essential):
            if index >> (len(essential) - 1 - i) & 1:
                row |= 1 << (n - k)
        t.append(int(truth_table[row]))
    if len(essential) >= 11:
        return _body_chunked(t, n, essential)
    # Below e = 9 the chunks never won ([ablations.chunks_from_nine_20261217]).
    chunked = _body_chunked(t, n, essential) if len(essential) >= 9 else None
    prefix = _prefix(n, essential)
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
    plain = prefix + "".join(chain) + drain + _test(2) + "[" + _INC1 + "]"
    return plain if chunked is None or len(plain) <= len(chunked) else chunked


def lorry_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return lorry(request.table)
