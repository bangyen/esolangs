r"""Model Bruijndejx from https://esolangs.org/wiki/Bruijndejx (139554).

A blind reader's copy (2026-12-25), written from the page alone: a lazy
(call-by-need) Krivine machine, where ours is call-by-name; the two agree on
every value and differ only in step counts.  Two of our Decisions are built
in: only the final item may be a bare expression (the copy ran any bare
segment as an anonymous declaration), and a duplicate declaration is refused
(the copy let the last one win).  One more reading is ours, which our
docstring states (``$Name`` "substitutes the declaration's text") but does
not list as a Decision: a ``$`` substitution happens when it is reached, so a
macro that names itself unfolds as far as the run needs (the copy expanded
every macro before running and refused a recursive one).
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random


class _ModelError(Exception):
    pass


class _CapError(Exception):
    pass


NAME_START = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
NAME_CHARS = NAME_START | set("0123456789'")
DIGITS = set("0123456789")
PRIMS = {"/": 1, "\\": 1, "?": 3, "*": 0}


def _tokenize(src):
    toks = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "#":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c.isspace():
            i += 1
            continue
        if c in NAME_START:
            j = i
            while j < n and src[j] in NAME_CHARS:
                j += 1
            toks.append(("name", src[i:j]))
            i = j
            continue
        if c in DIGITS:
            j = i
            while j < n and src[j] in DIGITS:
                j += 1
            toks.append(("num", int(src[i:j])))
            i = j
            continue
        if c == "$":
            j = i + 1
            if j >= n or src[j] not in NAME_START:
                raise _ModelError("$ not followed by a name")
            k = j
            while k < n and src[k] in NAME_CHARS:
                k += 1
            toks.append(("macro", src[j:k]))
            i = k
            continue
        if c in "[].:=;" or c in PRIMS:
            toks.append((c, c))
            i += 1
            continue
        raise _ModelError(f"bad character {c!r}")
    return toks


# Terms: ('v', i) ('l', body) ('a', fun, arg) ('r', name) ('m', name)
#        ('p', c) ('f', id)


def _parse_expr(toks, pos, closer):
    """Parse a postfix sequence until `closer` (']' or None=end)."""
    stack = []

    def apply_once():
        while len(stack) < 2:
            stack.insert(0, ("v", 0))
        y = stack.pop()
        x = stack.pop()
        stack.append(("a", y, x))

    while pos < len(toks):
        kind, val = toks[pos]
        if kind == "]":
            if closer != "]":
                raise _ModelError("unmatched ]")
            break
        pos += 1
        if kind == "[":
            body, pos = _parse_expr(toks, pos, "]")
            if pos >= len(toks) or toks[pos][0] != "]":
                raise _ModelError("unclosed [")
            pos += 1
            stack.append(("l", body))
        elif kind == "num":
            stack.append(("v", val))
        elif kind == "name":
            stack.append(("r", val))
        elif kind == "macro":
            stack.append(("m", val))
        elif kind in PRIMS:
            stack.append(("p", kind))
        elif kind == ".":
            apply_once()
        elif kind == ":":
            apply_once()
            apply_once()
        else:
            raise _ModelError(f"unexpected {kind!r}")
    else:
        if closer == "]":
            raise _ModelError("unclosed [")
    if not stack:
        stack.append(("v", 0))
    while len(stack) > 1:
        apply_once()
    return stack[0], pos


def _parse_program(src):
    toks = _tokenize(src)
    segs, cur = [], []
    for t in toks:
        if t[0] == ";":
            segs.append(cur)
            cur = []
        else:
            cur.append(t)
    segs.append(cur)
    segs = [seg for seg in segs if seg]
    defs = {}
    last = None
    for number, seg in enumerate(segs):
        if len(seg) >= 2 and seg[0][0] == "name" and seg[1][0] == "=":
            name, body = seg[0][1], seg[2:]
            # Ours: a duplicate declaration is refused.
            if name in defs:
                raise _ModelError("duplicate declaration")
        else:
            # Ours: only the final item may be a bare expression.
            if number < len(segs) - 1:
                raise _ModelError("bare expression before the last item")
            name, body = None, seg
        if any(t[0] == "=" for t in body):
            raise _ModelError("stray =")
        term, _ = _parse_expr(body, 0, None)
        if name is None:
            name = ("anon", len(defs))
        defs[name] = term
        last = name
    if last is None:
        raise _ModelError("empty program")
    return defs, last


def _compile(defs):
    """Return each declaration frozen as a value, and its raw text as a macro."""

    def check(t):
        tag = t[0]
        if tag == "l":
            check(t[1])
        elif tag == "a":
            check(t[1])
            check(t[2])
        elif tag in "rm" and t[1] not in defs:
            raise _ModelError(f"undefined name {t[1]}")

    def freeze(t, d, nm):
        tag = t[0]
        if tag == "v":
            return t if t[1] < d else ("f", (nm, t[1] - d))
        if tag == "l":
            return ("l", freeze(t[1], d + 1, nm))
        if tag == "a":
            return ("a", freeze(t[1], d, nm), freeze(t[2], d, nm))
        return t

    for t in defs.values():
        check(t)
    # Ours: a macro is substituted when it is reached, in the use site's
    # environment (the copy expanded it ahead and refused recursion).
    return {nm: freeze(t, 0, nm) for nm, t in defs.items()}, defs


class _Thunk:
    __slots__ = ("busy", "env", "term", "val")

    def __init__(self, term, env):
        self.term, self.env, self.val, self.busy = term, env, None, False


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the bits written."""
    out = []
    try:
        defs, last = _parse_program(source)
        code, raw = _compile(defs)
    except (_ModelError, RecursionError):
        return ("err", "")
    gl = {nm: _Thunk(t, None) for nm, t in code.items()}
    bits = [c for c in stdin if c in "01"]
    ip = 0
    steps = [0]

    def tick():
        steps[0] += 1
        if steps[0] > max_steps:
            raise _CapError()

    def evaluate(term, env, stack):
        """Reduce to a top-level value: (head, args) with empty stack."""
        while True:
            tick()
            tag = term[0]
            if tag == "a":
                stack.append((0, _Thunk(term[2], env)))
                term = term[1]
                continue
            if tag == "l":
                if not stack:
                    return ("lam", [])
                k, th = stack.pop()
                if k == 1:
                    th.val = ("clo", term, env)
                    th.busy = False
                    continue
                env = (th, env)
                term = term[1]
                continue
            if tag == "m":
                # Ours: the raw text, bound by the use site's lambdas; an
                # index past them is free, an error when reached.
                term = raw[term[1]]
                continue
            if tag == "v" or tag == "r":
                if tag == "v":
                    e = env
                    for _ in range(term[1]):
                        if e is None:
                            raise _ModelError("free index")
                        e = e[1]
                    if e is None:
                        raise _ModelError("free index")
                    th = e[0]
                else:
                    th = gl[term[1]]
                v = th.val
                if v is not None:
                    if v[0] == "clo":
                        term, env = v[1], v[2]
                    else:
                        for a in reversed(v[2]):
                            stack.append((0, a))
                        term, env = v[1], None
                    continue
                if th.busy:
                    raise _CapError()  # black hole: evaluation never finishes
                th.busy = True
                stack.append((1, th))
                term, env = th.term, th.env
                continue
            # primitive or free constant: a value; collect all its args
            args = []
            while stack:
                tick()
                k, th = stack.pop()
                if k == 1:
                    th.val = ("pap", term, list(args))
                    th.busy = False
                else:
                    args.append(th)
            return (term, args)

    try:
        term, env, stack = ("r", last), None, []
        while True:
            head, args = evaluate(term, env, stack)
            if head == "lam" or head[0] != "p":
                return ("err", "".join(out))
            c = head[1]
            ar = PRIMS[c]
            if len(args) < ar:
                return ("err", "".join(out))
            tick()
            if c == "*":
                return ("ok", "".join(out))
            if c == "/" or c == "\\":
                out.append("0" if c == "/" else "1")
                nxt = args[0]
            else:
                if ip < len(bits):
                    nxt = args[0] if bits[ip] == "0" else args[1]
                    ip += 1
                else:
                    nxt = args[2]
            extra = args[ar:]
            stack = [(0, a) for a in reversed(extra)]
            th = _Thunk(("v", 0), (nxt, None))
            term, env = th.term, th.env
    except _CapError:
        return ("cap", "".join(out))
    except Exception:
        return ("err", "".join(out))


_ATOMS = ["*", "*", "/", "\\", "?", ".", ".", ":", "f", "g", "$f", "$g"]


def programs(seed, count, examples):
    """Yield random declarations over every token, and examples with a change."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 5)))
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(r"01*/\?.:[]$; =fg")
            yield "".join(code), stdin
        else:
            decls = [f"{n} = {_expr(rng, 0)};" for n in "fg" if rng.random() < 0.95]
            yield " ".join([*decls, "main = " + _expr(rng, 0)]), stdin


def _expr(rng, depth):
    """A postfix run; indices mostly bound (one in ten may be free)."""
    parts = []
    for _ in range(rng.randint(1, 6)):
        roll = rng.random()
        if depth < 3 and roll < 0.25:
            parts.append("[" + _expr(rng, depth + 1) + "]")
        elif roll < 0.45:
            parts.append(str(rng.randrange(depth + (rng.random() < 0.1) or 1)))
        else:
            parts.append(rng.choice(_ATOMS))
    return " ".join(parts)
