"""Shakespeare: exact max over stored values of min(width-3, width-4 pack length).

A play is a fixed decoder (1832 + 31 if inverted characters at n=8, 2098 + 31
at n=9) plus the shortest of the NAF, run and windowed packs, so its length is
at most decoder + min(E3, E4).  Both greedy window scans run LSB first; each
digit is charged as emitted (zero 6, nonzero 22 + its name, a window's w - 1
zeros 6 each), casts once on first use, and the top bit's finish is exact.
The model is checked against ``_windowed_pack`` before the search.

The search windows on encoder ``a``: a value with min >= floor has a prefix cost
of ``a`` within [floor - best completion, best prefix], so state (key, e_a) keeps
the Pareto set of (e_other, -pop) and the result is exact over values with
min >= floor and pop <= cap.  Usage: ``packed_max.py n floor cap a``; n=8 with
``3568 128 3`` prints 3571.
"""

import random
import sys

from esolangs.languages.shakespeare import generator as gen

NAME = {1: 3, -1: 3, 3: 4, -3: 4, 5: 4, -5: 4, 7: 5, -7: 5}
CASTS = [-7, -5, -3, 3, 5, 7]
INDEX = {x: i for i, x in enumerate(CASTS)}

State = tuple[int, int, int]
Key = tuple[State, State, int, int]


def step(w: int, st: State, b: int) -> tuple[State, int, int]:
    """One bit through a width-``w`` scan: new state, charge, cast bit."""
    carry, k, part = st
    half = 1 << (w - 1)
    if k == 0:
        if b == carry:
            return (carry, 0, 0), 6, 0
        k, part = 1, b
    else:
        part |= b << k
        k += 1
    if k < w:
        return (carry, k, part), 0, 0
    g = (part + carry + half) % (2 * half) - half
    cast = 1 << INDEX[g] if g in INDEX else 0
    return (int(g < 0), 0, 0), 22 + NAME[g] + 6 * (w - 1), cast


def cast_cost(mask: int) -> int:
    if not mask:
        return 0
    cost = len("[Exit Hamlet]") + len("[Enter Hamlet] Romeo:") + 2
    for i, x in enumerate(CASTS):
        if mask >> i & 1:
            name, expr = gen._DIGITS[x]
            cost += len(f"{name}, a man.") + 1
            cost += len(f"[Enter {name}] Romeo: You are {expr}. [Exit {name}]") + 1
    return cost


def finish(w: int, st: State, t: int, mask: int) -> int:
    """Cost added once bit ``t`` (a one) is the top bit: padding, top digit, casts."""
    carry, k, part = st
    half = 1 << (w - 1)
    length = t + w + 2
    at = t + 1 - k
    digits: list[tuple[int, int]] = []
    if k:
        g = (part + carry + half) % (2 * half) - half
        digits.append((at, g))
        carry = int(g < 0)
        at += w
    while at + w <= length:
        if carry == 0:
            at += 1
            continue
        g = (carry + half) % (2 * half) - half
        digits.append((at, g))
        carry = int(g < 0)
        at += w
    for _, g in digits:
        if g in INDEX:
            mask |= 1 << INDEX[g]
    if digits:
        cost = sum(22 + NAME[g] + 6 * (w - 1) for _, g in digits[:-1])
        cost += NAME[digits[-1][1]]
        a = t + 1
        for pos, _ in digits:
            cost += 6 * max(0, pos - a)
            a = pos + w
        top = digits[-1][0] + 1
    else:
        cost = -22 - 6 * (w - 1)
        top = t - w + 2
    chunks = max(1, -(-(top - 1) // gen._CHUNK))
    cost += chunks * len("You are .") + (chunks - 1) * 4
    return cost + cast_cost(mask) + len(gen._HEAD)


def step2(key: Key, b: int) -> tuple[Key, tuple[int, int]]:
    s3, s4, m3, m4 = key
    n3, c3, k3 = step(3, s3, b)
    n4, c4, k4 = step(4, s4, b)
    return (n3, n4, m3 | k3, m4 | k4), (c3, c4)


def ends(key: Key, t: int) -> tuple[int, int]:
    return finish(3, key[0], t, key[2]), finish(4, key[1], t, key[3])


def model(v: int) -> tuple[int, int]:
    key: Key = ((0, 0, 0), (0, 0, 0), 0, 0)
    e = [0, 0]
    for t in range(v.bit_length()):
        key, c = step2(key, v >> t & 1)
        e = [e[0] + c[0], e[1] + c[1]]
    f = ends(key, v.bit_length() - 1)
    return e[0] + f[0], e[1] + f[1]


def solve(rows: int, floor: int, cap: int, a: int) -> tuple[int, int]:
    """(max min(E3, E4) over values with min >= floor and pop <= cap, a witness)."""
    ia, ib = (0, 1) if a == 3 else (1, 0)
    start: Key = ((0, 0, 0), (0, 0, 0), 0, 0)
    reach: list[set[Key]] = [{start}]
    for t in range(rows):
        reach.append({step2(k, b)[0] for k in reach[t] for b in (0, 1)})
    fut: list[dict[Key, int]] = [{} for _ in range(rows + 1)]
    fut[rows] = dict.fromkeys(reach[rows], -(10**9))
    for t in range(rows - 1, -1, -1):
        for key in reach[t]:
            best = -(10**9)
            for b in (0, 1):
                nk, c = step2(key, b)
                g = c[ia] + fut[t + 1][nk]
                if b:
                    g = max(g, c[ia] + ends(nk, t)[ia])
                best = max(best, g)
            fut[t][key] = best
    cur: dict[tuple[Key, int], list[tuple[int, int, int]]] = {(start, 0): [(0, 0, 0)]}
    best = (-1, 0)
    for t in range(rows):
        nxt: dict[tuple[Key, int], list[tuple[int, int, int]]] = {}
        for (key, ea), front in cur.items():
            for b in (0, 1):
                nk, c = step2(key, b)
                fa = ea + c[ia]
                if b:
                    f = ends(nk, t)
                    if fa + f[ia] >= floor:
                        for eb, pop, v in front:
                            m = min(fa + f[ia], eb + c[ib] + f[ib])
                            if pop + 1 <= cap and m > best[0]:
                                best = (m, v | 1 << t)
                if t + 1 < rows and fa + fut[t + 1][nk] >= floor:
                    nxt.setdefault((nk, fa), []).extend(
                        (eb + c[ib], pop + b, v | b << t)
                        for eb, pop, v in front
                        if pop + b <= cap
                    )
        for k, lst in nxt.items():  # Pareto: larger e_other, smaller pop
            lst.sort(key=lambda x: (x[1], -x[0]))
            keep, top = [], -(10**9)
            for item in lst:
                if item[0] > top:
                    keep.append(item)
                    top = item[0]
            nxt[k] = keep
        cur = nxt
    return best


if __name__ == "__main__":
    n, floor, cap, a = map(int, sys.argv[1:5])
    rows = 1 << n
    rng = random.Random(1)
    for _ in range(200):
        v = rng.getrandbits(rows - 1) | 1 << (rows - 1)
        real = tuple(sum(map(len, gen._windowed_pack(v, w))) for w in (3, 4))
        assert model(v) == real, (v, model(v), real)
    best, v = solve(rows, floor, cap, a)
    assert best < floor or model(v) == tuple(
        sum(map(len, gen._windowed_pack(v, w))) for w in (3, 4)
    )
    print("max min(E3, E4):", best, "witness pop", v.bit_count())


def route_max(rows: int, w: int) -> tuple[int, int]:
    """(max E_w, a maximiser with the fewest ones) over all stored values."""
    best: tuple[int, int, int] = (-1, 0, 0)
    cur: dict[tuple[State, int], tuple[int, int, int]] = {((0, 0, 0), 0): (0, 0, 0)}
    for t in range(rows):
        nxt: dict[tuple[State, int], tuple[int, int, int]] = {}
        for (st, mask), (e, negpop, v) in cur.items():
            for b in (0, 1):
                ns, c, k = step(w, st, b)
                item = (e + c, negpop - b, v | b << t)
                if b:
                    end = (item[0] + finish(w, ns, t, mask | k), item[1], item[2])
                    best = max(best, end)
                key = (ns, mask | k)
                if key not in nxt or item[:2] > nxt[key][:2]:
                    nxt[key] = item
        cur = nxt
    return best[0], best[2]
