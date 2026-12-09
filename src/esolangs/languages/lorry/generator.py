"""Lorry Boolean program generator: a unary row-index lookup run from depot 0.

Depot 0's fuel is infinite, so every test starts and ends there: ``'-'*2k``
then ``'>'*k``, ``-``, ``'<'*k`` leaves exactly ``x_k`` in the tank back
home, and ``[`` enters iff it is 1 with the tank empty again.  The
essential inputs build the row index in depot 1: Horner doubling over the
leading ones, then one multiply and unary weights for the rest.  Doubling
moves the index through the nearest empty depot, an emptied input's where
one exists, since every index unit pays the trip.  Bounded guards
withdraw consecutive unchanged rows in one visit, returning home to test
the withdrawn units. Each
change adjusts the answer in depot 2 by ``t[j] - t[j-1]``; depot 1 is then
drained (unless the chain reached the last index) and the answer moved there.

Size:
    O(n^2) prefix plus at most 17 chars per row; n=4 parity: 300 chars;
    n=10 random 1847: 11,201 chars; n=16 zero first half: 330,568 chars
    against 658,006 random.  Steps: O(T), about 16 a row for the index
    trips once the scratch is depot 2.

Decisions:
    The index split is the closed-form cheapest: all-unary weights cost
    2^(n+1) chars but no loop, each Horner stage 12d+35+4k for scratch d,
    so unary wins through n = 7. At n = 8 random 1847: 3,055 chars.  Depot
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
        j = e - m
        cost = 0 if essential[0] == 1 else 4 * essential[0] + 9
        cost += sum(
            12 * _scratch(n, essential, i) + 26 + 4 * k + 9
            for i, k in enumerate(essential[1:m], 1)
        )
        if j:
            cost += 12 * _scratch(n, essential, m) + 22 + 2 * (1 << j)
        return cost + sum(
            4 * k + 2 * (1 << (e - 1 - i)) + 7
            for i, k in enumerate(essential)
            if i >= m
        )

    best, plan = unary(), 0
    for m in range(2, e + 1):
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
    if m < e:
        d = _scratch(n, essential, m)
        prefix += _scale(d, 1 << (e - m)) + _back(d)
        prefix += "".join(
            _add(k, 1 << (e - 1 - i)) for i, k in enumerate(essential) if i >= m
        )
    return prefix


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


def _guard_run(count: int) -> str:
    """Withdraw up to count index units, then test all of them at home."""
    return "-->" + "-" * count + "<" + "[" * count


def _body(truth_table: str, n: int, essential: list[int]) -> str:
    """Return the index prefix and lookup chain for ``truth_table``."""
    prefix = _prefix(n, essential)
    # The table over the essential inputs, first essential most significant.
    t = []
    for index in range(1 << len(essential)):
        row = 0
        for i, k in enumerate(essential):
            if index >> (len(essential) - 1 - i) & 1:
                row |= 1 << (n - k)
        t.append(int(truth_table[row]))
    changes = [0, *(j for j in range(1, len(t)) if t[j] != t[j - 1])]
    last = changes[-1]
    # The guard peaks at count + 1 before returning home. Cap it by the
    # smaller of the unary prefix's largest arm and Horner's return.
    limit = min((1 << (n - 1)) + 1, 2 * n + 3)
    chunk = _guard_run(limit)
    chain = []
    for before, after in pairwise(changes):
        groups, tail = divmod(after - before, limit)
        chain.append(chunk * groups)
        if tail:
            chain.append(_guard_run(tail))
        chain.append(_INC2 if t[after] else _DEC2)
    chain.append("]" * last)
    head = _INC2 if t[0] else ""
    # A chain reaching the last index leaves the index at 0 already.
    drain = "" if last == len(t) - 1 else _DRAIN
    return prefix + head + "".join(chain) + drain + _test(2) + "[" + _INC1 + "]"


def lorry_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return lorry(request.table)
