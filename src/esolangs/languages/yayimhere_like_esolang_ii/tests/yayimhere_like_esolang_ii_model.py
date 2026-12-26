"""Model Yayimhere-like esolang II from https://esolangs.org/wiki/Yayimhere-like_esolang_II (204161).

A blind reader's copy (2026-12-10), written from the page and the Crazy J and
Unlambda pages it points to.  Two of our Decisions are built in, each marked
where it acts: the result is applied to one output consumer, as Crazy J's
reference interpreter does (the copy fed it native car and cdr), and an empty
program is an error (the copy read it as Crazy J's identity).  Input
characters are code points, a byte b entering as numeral b + 1, as in ours.
"""

# ruff: noqa: C901, N818, E501, E741, RUF059 -- the blind copy keeps its names and loops.

import random

APP, IND, A, E, H, I, M, R, Y, CAR, CDR, SUCC, ZERO, S1, NUM, CELL, SYM = range(17)
ARITY = {
    A: 2,
    E: 5,
    H: 3,
    I: 1,
    M: 1,
    R: 3,
    Y: 1,
    CAR: 2,
    CDR: 2,
    SUCC: 1,
    NUM: 2,
    CELL: 1,
    SYM: 10**9,
}
LETTER = {"a": A, "e": E, "h": H, "i": I, "m": M, "r": R, "y": Y}


class Err(Exception):
    pass


class SuccApplied(Err):
    """An output numeral gave a successor's result a further argument."""


class Cap(Exception):
    pass


def parse(src):
    stack = []
    root = None
    for ch in src:
        if ch in " \t\r\n\f\v":
            continue
        if root is not None:
            raise Err
        if ch == "^":
            stack.append([APP, None, None])
            continue
        if ch not in LETTER:
            raise Err
        cur = [LETTER[ch], None, None]
        while stack:
            top = stack[-1]
            if top[1] is None:
                top[1] = cur
                break
            top[2] = cur
            cur = stack.pop()
        else:
            root = cur
    if root is None and not stack:
        # Decision: an empty program is an error (Crazy J's empty identity is its own syntax).
        raise Err
    if root is None:
        raise Err
    return root


def strip_comments(src):
    out = []
    for line in src.split("\n"):
        i = line.find("#")
        out.append(line if i < 0 else line[:i])
    return "\n".join(out)


class Machine:
    def __init__(self, max_steps):
        self.steps = 0
        self.max = max_steps

    def whnf(self, root):
        """Return (head, stack) with stack of APP nodes, innermost last."""
        stack = []
        node = root
        while True:
            k = node[0]
            if k == IND:
                node = node[1]
            elif k == APP:
                stack.append(node)
                node = node[1]
            else:
                n = ARITY.get(k)
                if n is None:  # data: ZERO, S1
                    if stack:
                        raise SuccApplied if k == S1 else Err
                    return node, stack
                if len(stack) < n:
                    return node, stack
                if self.steps >= self.max:
                    raise Cap
                self.steps += 1
                redex = stack[-n]
                args = [stack[-1 - i][2] for i in range(n)]
                del stack[-n:]
                if k == I:
                    res = args[0]
                elif k == M:
                    res = [APP, args[0], args[0]]
                elif k == A:
                    x, y = args
                    res = [APP, [APP, x, y], x]
                elif k == H:
                    x, y, z = args
                    res = [APP, [APP, [APP, x, y], z], y]
                elif k == R:
                    x, y, z = args
                    res = [APP, [APP, y, z], x]
                elif k == E:
                    x, y, z, w, v = args
                    res = [APP, [APP, x, y], [APP, [APP, z, w], v]]
                elif k == Y:
                    x = args[0]
                    res = [APP, x, [APP, [Y, None, None], x]]
                elif k == CAR:
                    res = args[0]
                elif k == CDR:
                    res = args[1]
                elif k == SUCC:
                    res = [S1, args[0], None]
                elif k == NUM:
                    f, x = args
                    v = node[1]
                    if v == 1:
                        res = [APP, f, x]
                    else:
                        res = [APP, f, [APP, [APP, [NUM, v - 1, None], f], x]]
                else:  # CELL
                    idx = node[1]
                    f = args[0]
                    if idx < len(self.inp):
                        num = [NUM, ord(self.inp[idx]) + 1, None]
                        nxt = [CELL, idx + 1, None]
                    else:
                        num = [NUM, 257, None]
                        nxt = [CELL, idx, None]
                    res = [APP, [APP, f, num], nxt]
                if res[0] == APP:
                    redex[0], redex[1], redex[2] = APP, res[1], res[2]
                else:
                    redex[0], redex[1], redex[2] = IND, res, None
                node = redex
                # restart unwinding from redex (stack already trimmed)

    def decode(self, n):
        t = [APP, [APP, n, [SUCC, None, None]], [ZERO, None, None]]
        count = 0
        while True:
            head, st = self.whnf(t)
            if head[0] == ZERO:
                return count
            if head[0] == S1:
                count += 1
                t = head[1]
                continue
            raise Err


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the bytes output so far."""
    return _run(source, stdin, max_steps)[:2]


def successor_applied(source, stdin, max_steps):
    """Whether the run errs because a successor's result got an argument.

    The copy fails at once; ours first counts the successor's argument and
    fails after, so it runs on where that count diverges.  The page leaves
    the order open and our Decisions do not name it.
    """
    return _run(source, stdin, max_steps)[2]


def _run(source, stdin, max_steps):
    out = []
    try:
        if any(ord(c) > 255 for c in stdin):
            return "err", "", False
        prog = parse(strip_comments(source))
        m = Machine(max_steps)
        m.inp = stdin
        lst = [APP, prog, [CELL, 0, None]]
        while True:
            # Decision: one output consumer, as Crazy J's reference interpreter: the list
            # is applied to a pair receiver that must get exactly the head and the tail.
            h, st = m.whnf([APP, lst, [SYM, None, None]])
            if h[0] != SYM or len(st) != 2:
                raise Err
            v = m.decode(st[-1][2])
            if v >= 257:
                return "ok", "".join(out), False
            if v == 0:
                return "err", "".join(out), False
            out.append(chr(v - 1))
            lst = st[-2][2]
    except Cap:
        return "cap", "".join(out), False
    except Err as e:
        return "err", "".join(out), isinstance(e, SuccApplied)


# Page combinators (B, B1, C, D, F, L, T, O, Q, Q1, V, Q2-like) as building blocks.
_PIECES = [
    "^^hei",
    "^ei",
    "^^rrr",
    "^m^^hei",
    "^^^rrri",
    "^^r^hrr",
    "^hr",
    "^^^eiii",
    "^^^^ei^^rrrir",
    "^^r^^heir",
    "^^r^^rir^ei",
    "^^r^h^^heir",
]
_B, _C, _T, _V = "^^hei", "^^rrr", "^^^rrri", "^^r^^^^ei^^rrrirr"


def _ap(f, *args):
    for a in args:
        f = "^" + f + a
    return f


def _spoil(rng, s, p, alpha):
    if rng.random() >= p or not s:
        return s
    i = rng.randrange(len(s))
    return s[:i] + (rng.choice(alpha) if rng.random() < 0.5 else "") + s[i + 1 :]


def _term(rng, n, leaves):
    if n == 1:
        return rng.choice(leaves)
    k = rng.randint(1, n - 1)
    return "^" + _term(rng, k, leaves) + _term(rng, n - k, leaves)


def _numeral_map(rng, d):
    """A function on a numeral: i, m, a piece, or B of two such."""
    pick = rng.choices([0, 1, 2, 3], [3, 2, 2, 1.5 if d < 2 else 0])[0]
    if pick == 3:
        return _ap(_B, _numeral_map(rng, d + 1), _numeral_map(rng, d + 1))
    return ["i", "m", _term(rng, 2, [*_PIECES, *"iiaehr"])][pick]


def _list_map(rng, d):
    """A list -> list function: rewrite heads, recurse on the tail."""
    if d > 3 or rng.random() < 0.2:
        return "i"
    f = _ap(_B, _V, _numeral_map(rng, 0)) if rng.random() < 0.7 else _V
    return _ap(_T, rng.choice([f, _ap(_C, _ap(_B, _B, f), _list_map(rng, d + 1))]))


def programs(seed, count, examples):
    """Yield list maps, random terms over every combinator, and examples with one change."""
    rng = random.Random(seed)
    for _ in range(count):
        roll = rng.random()
        if roll < 0.15:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("^aehimry")
            yield (
                "".join(code),
                "".join(rng.choice("01") for _ in range(rng.randint(0, 3))),
            )
        elif roll < 0.6:
            stdin = "".join(
                rng.choice("\x00\x01\x02\x03\x03") for _ in range(rng.randint(0, 5))
            )
            yield _spoil(rng, _list_map(rng, 0), 0.02, "^ikrh"), stdin
        else:
            leaves = "aehimryiirh"
            code = (
                _term(rng, rng.randint(1, 9), leaves)
                if rng.random() < 0.5
                else _term(rng, rng.randint(1, 6), [*_PIECES, *"iiaehr"])
            )
            stdin = "".join(rng.choice("01\x00A") for _ in range(rng.randint(0, 4)))
            yield _spoil(rng, code, 0.02, "^ik"), stdin
