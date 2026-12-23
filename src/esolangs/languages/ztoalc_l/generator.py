"""ZTOALC L Boolean program generator: a prefix sweep, then a subfunction lookup.

A line runs only when the Collatz walk of line numbers reaches it, and a
taken ``jump if`` moves one line up instead, so a run of ``jump if 1`` lines
is a corridor and a ``jump if u[i]`` in one is an exit when ``u[i]`` is 0.
The page leaves a new array's cells unstated, so a fill loop under stage 2's
corridor first writes 1 to every cell the sweeps read (:func:`_fill`).  A
ladder climbs from it: an odd blank line p goes to 3p + 1, whose ``jump if 1``
steps to 3p + 2, odd again, so a rung triples in two lines.  The program
then reads the first n - m bits into ``x`` (a loop), clears ``u[x]``, and
sweeps R = 2^(n - m) prefix rows, one every 4 lines from P1; the hit row
exits to its landing line ``y = id``, naming the subfunction of the last m
bits.  A filler block and a halving descent set ``k = m``, restore ``u[x]``
and set ``x = y``; stage 2 is the same loop and sweep over rows
``id * 2^m + bits``, whose exits land on a block climbing to K = 2^b.  Both
routes then halve through the powers of two to line 2, ``print o``, where
``o`` is 48 + mm, moved by one at 2K on the non-exit route.

Every position but the ladder's is arithmetic on (n, m, n2): loops sit at
``c = 1 mod 4`` with body c, 3c + 1, (3c + 1)/2 and a corridor
[(3c + 1)/4, c) testing the counter at q; an exit chain 3q + 1 -> 2 ell ->
ell -> 3 ell + 1 reaches the next phase.  The ladder keeps its rung tops at
3 mod 4, so its jump lines are 2 mod 4 and miss the powers of two and the
descent's points; a rung stretches into a longer corridor only to steer,
below 54K, and each climbs to the least top from which the rungs left can
still reach loop 1's corridor (``_ladder``: those tops are worked out
backward from that corridor).  ``choose_m`` keeps stage 2's worst table
2^(2^m + m) under 2^(n - m - 4) rows, so a row literal of (n - m) log10 2
digits is shared by 2^m entries and size is O(T): 2^m grows like n.

Where the first n - m inputs interchange, loop 1 sums them instead of
doubling and sweeps n - m + 1 rows, one a sum (majority at n=12: 92,888 ->
35,786 chars, the floor K = 2^10 and its ladder).

Size:
    O(T), falling in steps as m grows: n=4 parity: 18,308 chars, mostly
    blank lines below the floor K = 2^9; n=12 random 1847:
    92,773 chars; n=16 random 1847: 1,457,933 chars (22.2 an entry;
    11.3 at n = 20, m = 3).

Decisions:
    One sweep over all T rows names each row, ``T log T`` characters (78 to
    79 an entry at n = 11..16).  Splitting at m bits shares each literal
    among 2^m entries.  A fill loop placed among the sweeps climbs a corridor
    of about Q1/24 lines a cell, T^2/n^2 steps; at the bottom it takes ten,
    and the ladder carries the pointer back up.  B0 = 10 is the least floor
    at which every plan to n = 200 finds a ladder (B0 = 9 fails at n = 11);
    through n = 10 a fill straddling stage 2's corridor allows 2^9
    ([ablations.low_floor_fill_20261222]).
    R/Q1 <= 0.24 (P1 > 12R keeps loop 1 off the landings) and a descent of
    a >= 4 halvings give 22.2 an entry at n = 16, against 31.3 at 0.14 and 6.
"""

from bisect import bisect_right

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Stage 2's floor exponent: K = 2^B0 lines at least.
_B0 = 10
#: Through n = 10 the floor is 2^9, with the fill loop straddling stage 2's
#: corridor (:func:`_fill`).  At n = 11 that ladder stops (n2 = 2 and 3).
_B0_LOW, _LOW_MAX_N = 9, 10

#: The fill block at floor 2^10: the program starts at 14 (``u = [N+1]``),
#: then 7 (``f = N``) -> 22, the loop _loop_from_ell(43): corridor 22..28
#: testing f at 27, body 29 -> 88 -> 44 -> 22; at f = 0, 27 falls to 82..85
#: -> 86 -> 43 -> 130, the ladder's first corridor, free to 255.  Every line
#: is below stage 2's corridor.
_FILL_ELL, _FILL_START = 43, 14


def _loop_from_ell(ell: int) -> dict[str, int]:
    """A loop whose exit chain is 2 ell -> ell (ell odd)."""
    e = (2 * ell - 4) % 6
    q = (2 * ell - e - 1) // 3
    c = q + 2 if (q + 2) % 4 == 1 else q + 4
    return {"ell": ell, "e": e, "q": q, "c": c, "lo": (3 * c + 1) // 4}


def _fill(l2: dict[str, int], b2: int) -> tuple[dict[str, int], int]:
    """The fill loop and the start line ``s``, whose half s/2 enters it.

    Below K = 2^10 the fixed block overlaps stage 2's loop, so the fill loop
    takes the least odd ell whose exit 3 ell + 1 clears stage 2's corridor:
    the loop's lines stay under the corridor and the ladder starts above it.
    """
    if b2 >= _B0:
        return _loop_from_ell(_FILL_ELL), _FILL_START
    ell = (l2["c"] - 1) // 3 + 1
    fill = _loop_from_ell(ell + 1 - ell % 2)
    half = -(-(fill["lo"] - 1) // 3)
    return fill, 2 * (half + 1 - half % 2)


def _loop_at(p: int) -> dict[str, int]:
    """A loop whose exit chain ends in the corridor just below line ``p``."""
    d = (p - 5) % 6
    loop = _loop_from_ell((p - 2 - d) // 3)
    loop.update(P=p, d=d)
    return loop


def _loop_lines(loop: dict[str, int]) -> list[tuple[int, int]]:
    """Every line a loop places, as half-open ranges."""
    ell, c = loop["ell"], loop["c"]
    return [
        (2 * ell - loop["e"], 2 * ell + 1),
        (ell, ell + 1),
        (c, c + 1),
        (3 * c + 1, 3 * c + 2),
        ((3 * c + 1) // 2, (3 * c + 1) // 2 + 1),
        (loop["lo"], c),
    ]


def choose_m(n: int) -> int:
    """Return the largest m with 2^m + 2m + 4 <= n, at least 1."""
    m = 1
    while (1 << (m + 1)) + 2 * (m + 1) + 4 <= n:
        m += 1
    return m


def _merge(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for lo, hi in sorted(ranges):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def _gap(blocked: list[tuple[int, int]], x: int) -> tuple[int, int] | None:
    """The free run [g0, g1] holding ``x``, or None if ``x`` is taken."""
    i = bisect_right(blocked, (x, 1 << 600))
    if i and x < blocked[i - 1][1]:
        return None
    g0 = blocked[i - 1][1] if i else 1
    return (g0, blocked[i][0] - 1 if i < len(blocked) else x + (1 << 600))


def _overlapping(
    blocked: list[tuple[int, int]], lo: int, hi: int
) -> list[tuple[int, int]]:
    """The blocked runs meeting [lo, hi]."""
    i = bisect_right(blocked, (lo, 1 << 600))
    if i and blocked[i - 1][1] > lo:
        i -= 1
    j = bisect_right(blocked, (hi, 1 << 600))
    return blocked[i:j]


def _rungs(lo: int, hi: int) -> list[tuple[int, int]]:
    """Inclusive [lo, hi] trimmed to its ends 3 mod 4, as a list."""
    lo += (3 - lo) % 4
    hi -= (hi - 3) % 4
    return [(lo, hi)] if lo <= hi else []


def _free(
    blocked: list[tuple[int, int]], ivs: list[tuple[int, int]]
) -> list[tuple[int, int]]:
    """Rung tops (3 mod 4) in ``ivs`` on no blocked line."""
    out = []
    for lo, hi in ivs:
        at = lo
        for b0, b1 in _overlapping(blocked, lo, hi):
            out += _rungs(at, b0 - 1)
            at = b1
        out += _rungs(at, hi)
    return out


def _ladder(
    blocked: list[tuple[int, int]], target: tuple[int, int], cap: int, t0: int
) -> list[tuple[int, int]]:
    """Corridors [q, p) climbing from ``t0`` until 3p + 1 lands in ``target``.

    A rung is a corridor of ``jump if 1`` from its q up to a blank odd p;
    3p + 1 is the next corridor's first line.  Kept at p = 3 mod 4, every q
    is 2 mod 4 and a one-line corridor (p = q + 1) is a pure rung, tripling.
    Backward from the target, level r holds every p from which r rungs
    reach it, a corridor longer than one line only below ``cap``; forward,
    each rung climbs to the least p its level holds.
    """
    levels = [_free(blocked, _rungs(-(-(target[0] - 1) // 3), (target[1] - 1) // 3))]
    while _climb(blocked, levels[-1], t0, cap) is None:
        tops = levels[-1]
        assert tops, "the ladder cannot reach its target"
        assert tops[-1][1] > t0, "the ladder cannot reach its target"
        qs: list[tuple[int, int]] = []
        for lo, hi in tops:
            for p0, p1 in _within_gaps(blocked, lo, hi):
                ext = min(p1, cap - 1)
                ext -= (ext - 3) % 4
                if p0 <= ext:  # a corridor of any length from its gap's floor
                    g = _gap(blocked, p0)
                    assert g is not None
                    qs.append((g[0], ext - 1))
                pure = max(p0, cap + (3 - cap) % 4)
                if pure <= p1:  # one line: q = p - 1
                    qs.append((pure - 1, p1 - 1))
        merged = _merge([(x, y + 1) for x, y in qs if x <= y])
        nxt = _free(blocked, [(-(-(x - 1) // 3), (y - 2) // 3) for x, y in merged])
        levels.append([(x, y - 1) for x, y in _merge([(x, y + 1) for x, y in nxt])])
    out = []
    q = t0
    for tops in reversed(levels):
        p = _climb(blocked, tops, q, cap)
        assert p is not None
        out.append((q, p))
        q = 3 * p + 1
    assert target[0] <= q <= target[1]
    return out


def _within_gaps(
    blocked: list[tuple[int, int]], lo: int, hi: int
) -> list[tuple[int, int]]:
    """Split [lo, hi] (ends 3 mod 4, all free) at blocked runs."""
    out = []
    for b0, b1 in _overlapping(blocked, lo, hi):
        if b0 > lo:
            out.append((lo, b0 - 1))
        lo = b1
    if lo <= hi:
        out.append((lo, hi))
    return out


def _climb(
    blocked: list[tuple[int, int]], tops: list[tuple[int, int]], q: int, cap: int
) -> int | None:
    """The least p = 3 mod 4 in ``tops`` that a corridor from q reaches."""
    g = _gap(blocked, q)
    if g is None:
        return None
    for lo, hi in tops:
        p = max(lo, q + 1)
        p += (3 - p) % 4
        if p > hi or p > g[1]:
            continue
        if p - q == 1 or p < cap:
            return p
    return None


def plan(n: int, m: int, n2: int, rows: int | None = None) -> dict[str, object]:
    """Return every position, from the arity, split and stage-2 width alone.

    ``rows`` is stage 1's row count where it is not ``2^(n - m)``.
    """
    e2, r = 1 << n2, rows or 1 << (n - m)
    b2 = max(n2 + 4, _B0_LOW if n <= _LOW_MAX_N else _B0)
    k = 1 << b2
    l2 = _loop_at(2 * k - 2 * e2)
    # Q1 = h2 * 2^a: the least meeting the module's R/Q1 bound and Q1 >= 4K,
    # h2 even in stage 2's corridor and a >= 4 for the descent's four
    # commands.  Loop 1's lines then clear the landings and fillers, and the
    # descent's points, all 0 mod 4, miss the ladder's rungs.
    lo2, q2 = l2["lo"] + 8, l2["q"] - 1
    need = max(-(-100 * r // 24), 4 * k + 512)
    best: tuple[int, int, int] | None = None
    for a in range(4, 9 + need.bit_length()):
        h = max(lo2, -(-need // (1 << a)))
        h += h % 2
        if h < q2 and (best is None or h << a < best[0]):
            best = (h << a, h, a)
    assert best is not None
    q1, h2, a = best
    p1 = 4 * (q1 - r)
    l1 = _loop_at(p1)
    p2 = l2["P"]
    fill, start = _fill(l2, b2)
    blocked = [(2, 3), (start // 2, start // 2 + 1), (start, start + 1)]
    blocked += _loop_lines(fill)
    blocked += [(1 << j, (1 << j) + 1) for j in range(2, b2 + 2)]
    blocked += [(h2 << j, (h2 << j) + 1) for j in range(1, a + 1)]
    blocked += [(k - e2, k), (p2 - 1 - l2["d"], 2 * k)]
    blocked += _loop_lines(l2) + _loop_lines(l1)
    blocked += [
        (p1 - 1 - l1["d"], p1 + 4 * r),
        (p1 // 2, p1 // 2 + 2 * r),
        (p1 // 4, q1 + 1),
    ]
    blocked = _merge(blocked)
    ladder = _ladder(blocked, (l1["lo"], l1["q"]), 54 * k, 3 * fill["ell"] + 1)
    return {
        "E2": e2,
        "R": r,
        "b2": b2,
        "K": k,
        "L2": l2,
        "h2": h2,
        "a": a,
        "Q1": q1,
        "P1": p1,
        "L1": l1,
        "fill": fill,
        "start": start,
        "ladder": ladder,
        "blocked": blocked,
    }


def _small(truth_table: str) -> str:
    """N = 1: four lines, 16 -> 8 -> 4 -> 2, and ``print t[input]``."""
    zero, one = (48 + int(b) for b in truth_table)
    lines = {
        16: "t = [50]",
        8: f"t[48] = {zero}",
        4: f"t[49] = {one}",
        2: "print t[input]",
    }
    return "\n".join(["16"] + [lines.get(u, "") for u in range(2, 17)]) + "\n"


def _constant(n: int, bit: str) -> str:
    """Read every input, two a line down the powers of two, and print ``bit``.

    ``v[input] = input`` reads an index then a value; cells 48 and 49 exist.
    """
    reads = (n + 1) // 2
    top = 1 << (reads + 2)
    lines = {top: "v = [50]", 2: f"print {48 + int(bit)}"}
    for j in range(reads):
        lines[top >> (j + 1)] = "x = input" if 2 * j + 1 == n else "v[input] = input"
    return "\n".join([str(top)] + [lines.get(u, "") for u in range(2, top + 1)]) + "\n"


def ztoalc_l(truth_table: str) -> str:
    """Build a ZTOALC L program printing ``truth_table[row]`` for the inputs."""
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    if len(set(truth_table)) == 1:
        return _constant(n, truth_table[0])
    if n == 1:
        return _small(truth_table)
    m = min(choose_m(n), n - 1)
    width = 1 << m
    r = 1 << (n - m)
    subs = [truth_table[i * width : (i + 1) * width] for i in range(r)]
    ids: dict[str, int] = {}
    for s in subs:
        ids.setdefault(s, len(ids))
    n2 = max(1, (len(ids) - 1).bit_length()) + m
    e2 = 1 << n2
    tab2 = ["?"] * e2
    for s, j in ids.items():
        tab2[j * width : (j + 1) * width] = s
    mm = "1" if tab2.count("1") <= tab2.count("0") else "0"
    tests = [b == mm for b in tab2]
    row_ids = [ids[s] for s in subs]
    # Interchangeable prefix inputs: a row a count of them, not a prefix.
    by_count = [row_ids[(1 << c) - 1] for c in range(n - m + 1)]
    if all(by_count[i.bit_count()] == ident for i, ident in enumerate(row_ids)):
        return _emit(n, m, n2, by_count, tests, mm, counted=True)
    return _emit(n, m, n2, row_ids, tests, mm)


def _emit(
    n: int,
    m: int,
    n2: int,
    row_ids: list[int],
    tests: list[bool],
    mm: str,
    *,
    counted: bool = False,
) -> str:
    """Place every line of the program.

    ``row_ids`` names each prefix row's subfunction and ``tests[i]`` says
    stage-2 row i exits (its bit is the minority ``mm``).  With ``counted``
    loop 1 sums the prefix bits instead of doubling, and a row is a sum.
    """
    width, r = 1 << m, len(row_ids)
    p = plan(n, m, n2, r)
    e2, k = p["E2"], p["K"]
    assert isinstance(e2, int)
    assert isinstance(k, int)
    lines: dict[int, str] = {}

    def put(u: int, cmd: str) -> None:
        assert u >= 2, (u, cmd)
        assert u not in lines, (u, cmd)
        lines[u] = cmd

    def loop(
        at: dict[str, int],
        body: tuple[str, str, str],
        test: str,
        exits: tuple[str, str],
    ) -> None:
        ell, c, lo = at["ell"], at["c"], at["lo"]
        put(2 * ell, exits[0])
        put(ell, exits[1])
        for u in range(2 * ell - at["e"], 2 * ell):
            put(u, "jump if 1")
        for u, cmd in zip((c, 3 * c + 1, (3 * c + 1) // 2), body, strict=True):
            put(u, cmd)
        for u in range(lo, c):
            put(u, f"jump if {test}" if u == at["q"] else "jump if 1")

    l2 = p["L2"]
    assert isinstance(l2, dict)
    p2 = l2["P"]
    put(2, "print o")
    put(2 * k, "o += 1" if mm == "0" else "o -= 1")
    for u in [*range(k - e2, k), *range(p2 - 1 - l2["d"], p2)]:
        put(u, "jump if 1")
    for u in range(p2, 2 * k):
        i = (u - p2) // 2
        put(u, f"jump if u[{i}]" if u % 2 == 0 and tests[i] else "jump if 1")
    loop(
        l2,
        ("x += x", "x += input", "k -= 1"),
        "k",
        (f"x -= {48 * (width - 1)}", "u[x] = 0"),
    )
    h2, a = p["h2"], p["a"]
    assert isinstance(h2, int)
    assert isinstance(a, int)
    descent = [f"k = {m}", "u[x] = 1", "x = y", f"o = {48 + int(mm)}"]
    for j in range(a, 0, -1):
        put(h2 << j, descent[a - j] if a - j < len(descent) else "")
    l1, p1 = p["L1"], p["P1"]
    assert isinstance(l1, dict)
    assert isinstance(p1, int)
    for u in range(p1 - 1 - l1["d"], p1):
        put(u, "jump if 1")
    for i, ident in enumerate(row_ids):
        u = p1 + 4 * i
        put(u, f"jump if u[{i}]")
        for off in (1, 2, 3):
            put(u + off, "jump if 1")
        put(u // 2, f"y = {ident}")
        put(u // 4, "jump if 1")
    loop(
        l1,
        ("" if counted else "x += x", "x += input", "k -= 1"),
        "k",
        (f"x -= {48 * (n - m if counted else r - 1)}", "u[x] = 0"),
    )
    size = max(r, e2)
    fill, start = p["fill"], p["start"]
    assert isinstance(fill, dict)
    assert isinstance(start, int)
    put(start, f"u = [{size + 1}]")
    put(start // 2, f"f = {size}")
    loop(
        fill,
        ("u[f] = 1", "f -= 1", ""),
        "f",
        (f"k = {n - m - 1}", "x = input"),
    )
    ladder = p["ladder"]
    assert isinstance(ladder, list)
    for j, (q, top) in enumerate(ladder):
        for u in range(q, top):
            put(u, "jump if 1")
        put(top, "u[0] = 1" if j == 0 else "")
    top = max(lines)
    return (
        "\n".join([str(start)] + [lines.get(u, "") for u in range(2, top + 1)]) + "\n"
    )


def ztoalc_l_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return ztoalc_l(request.table)
