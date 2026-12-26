"""Model Very logical esolang from its esolangs.org page (206095).

https://esolangs.org/wiki/Very_logical_esolang

A blind reader's copy (2026-12-10), written from the page and the two pages
it links (Combinatory logic, Unlambda), as a script; ``run`` wraps its logic
without exiting.  It already read our Decisions as we do: ``G``, ``L`` and
``O`` from the linked table, a bare ``1``/``0`` printing its bit and going
on as ``I``, ``?xy`` at EOF as ``I``, a stuck head's arguments searched left
to right, special-combinator I/O only, and bits as characters.  None is
built in beyond the copy's own reading.  Framing only: its 10,000-character
output cap is dropped (``max_steps`` bounds a run).  It reads an input
character other than ``0`` or ``1`` as ``0`` where ours refuses it; inputs
here are ``0``/``1`` only.
"""

import random

ARITY = {"I": 1, "C": 3, "G": 4, "L": 2, "O": 2, "1": 0, "0": 0, "?": 2}


class MalformedError(Exception):
    """The program is not one expression in either syntax."""


def bad(msg):
    raise MalformedError(msg)


def parse_cc(s):
    stack = [[]]
    for ch in s:
        if ch.isspace():
            continue
        if ch == "(":
            stack.append([])
        elif ch == ")":
            if len(stack) < 2:
                bad("unmatched )")
            items = stack.pop()
            if not items:
                bad("empty parentheses")
            stack[-1].append(fold(items))
        elif ch in ARITY:
            stack[-1].append(ch)
        else:
            bad(f"bad character {ch!r} in CC syntax")
    if len(stack) != 1:
        bad("unmatched (")
    if not stack[0]:
        bad("empty program")
    return fold(stack[0])


def fold(items):
    t = items[0]
    for x in items[1:]:
        t = (t, x)
    return t


def parse_ul(s):
    # prefix notation; each frame is [needed children collected so far]
    stack = []  # partial application nodes: lists of collected children
    result = None
    for ch in s:
        if ch.isspace():
            continue
        if ch == "`":
            if result is not None:
                bad("trailing input after complete term")
            stack.append([])
            continue
        a = ch.upper() if ch in "cgilo" else ch
        if a not in ARITY or ch in "CGILO":
            bad(f"bad character {ch!r} in Unlambda syntax")
        if result is not None:
            bad("trailing input after complete term")
        t = a
        while True:
            if not stack:
                result = t
                break
            stack[-1].append(t)
            if len(stack[-1]) == 2:
                t = tuple(stack.pop())
            else:
                break
    if stack:
        bad("incomplete application")
    if result is None:
        bad("empty program")
    return result


def parse(src):
    if "`" in src:
        return parse_ul(src)
    letters = {c for c in src if c.isalpha()}
    if letters and all(c.islower() for c in letters):
        return parse_ul(src)
    return parse_cc(src)


def app(h, args):
    # apply h to args (list, first arg first)
    for a in args:
        h = (h, a)
    return h


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the bits printed."""
    try:
        term = parse(source)
    except MalformedError:
        return "err", ""
    data = stdin
    nl = data.find("\n")
    if nl >= 0:
        data = data[:nl]
    pos = 0
    out = []
    steps = 0
    work = [term]

    while work:
        t = work.pop()
        args = []
        while type(t) is tuple:
            args.append(t[1])
            t = t[0]
        args.reverse()  # first argument first
        n = len(args)
        r = ARITY[t]
        if r <= n:
            steps += 1
            if steps > max_steps:
                return "cap", "".join(out)
            if t == "I":
                new = app(args[0], args[1:])
            elif t == "C":
                x, y, z = args[0], args[1], args[2]
                new = app(((x, z), y), args[3:])
            elif t == "G":
                x, y, z, w = args[:4]
                new = app(((x, w), (y, z)), args[4:])
            elif t == "L":
                x, y = args[0], args[1]
                new = app((x, (y, y)), args[2:])
            elif t == "O":
                x, y = args[0], args[1]
                new = app((y, (x, y)), args[2:])
            elif t == "?":
                x, y = args[0], args[1]
                if pos < len(data):
                    b = data[pos]
                    pos += 1
                    pick = x if b == "1" else y
                    new = app(pick, args[2:])
                else:
                    new = app("I", args[2:])
            else:  # '1' or '0': identity with output, arity 0
                out.append(t)
                new = app("I", args)
            work.append(new)
        else:
            work.extend(reversed(args))
    return "ok", "".join(out)


def programs(seed, count, examples):
    """Yield random expressions in both syntaxes, and examples with a change."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choices("01", k=rng.randint(0, 4)))
        roll = rng.random()
        if roll < 0.15:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("CGILO10?()cgilo` ")
            yield "".join(code), stdin
        elif roll < 0.2:
            text = rng.choices("CGILO10?()cgilo`` \n", k=rng.randint(0, 7))
            yield "".join(text), stdin
        else:
            term = _term(rng, rng.randint(1, 16))
            yield (_cc(term) if rng.random() < 0.5 else _un(term)), stdin


def _term(rng, k):
    if k == 1:
        return rng.choice("CGILO10?10?")
    a = rng.randint(1, k - 1)
    return (_term(rng, a), _term(rng, k - a))


def _cc(t, *, arg=False):
    if isinstance(t, str):
        return t
    s = _cc(t[0]) + _cc(t[1], arg=True)
    return f"({s})" if arg else s


def _un(t):
    return t.lower() if isinstance(t, str) else "`" + _un(t[0]) + _un(t[1])
