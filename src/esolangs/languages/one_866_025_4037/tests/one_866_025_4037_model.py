"""Model 1-866-025-4037 from https://esolangs.org/wiki/1-866-025-4037 (205496).

A blind reader's copy (2026-12-03), written from the page alone.  It derived
k, o, q and r from the page's table (K'xy = y, Oxy = y(xy), Qxyz = y(xz),
Rxyz = yzx), printed a bare ``0``/``1`` head before halting (the truth
machine needs it), and halted at a ``?`` read past the end of input.  One of
our Decisions is built in: terms are copied, not shared, so each copy of a
``0``/``1`` prints when it reaches the head; the blind copy offered both and
defaulted to call-by-need sharing, which the page does not decide.  The copy
skipped input characters other than ``0``/``1``; inputs here are only those.
"""

import random

ARITY = {"k": 2, "o": 2, "q": 3, "r": 3, "0": 1, "1": 1, "?": 2}


def _parse(source):
    # prefix syntax: ` takes two expressions. Iterative (no recursion limit).
    toks = [c for c in source if not c.isspace()]
    if not toks:
        raise ValueError("empty program")
    stack = []  # partially built applications: [fn_or_None]
    result = None
    for c in toks:
        if result is not None:
            raise ValueError("trailing text after complete expression")
        if c == "`":
            stack.append([None])
            continue
        if c not in ARITY:
            raise ValueError(f"unknown character {c!r}")
        node = ["C", c, None]
        while True:
            if not stack:
                result = node
                break
            top = stack[-1]
            if top[0] is None:
                top[0] = node
                break
            stack.pop()
            node = ["A", top[0], node]
    if result is None:
        raise ValueError("incomplete expression")
    return result


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the bits printed."""
    try:
        cur = _parse(source)
    except ValueError:
        return "err", ""
    bits = [c for c in stdin if c in "01"]
    pos = 0
    out = []
    steps = 0
    while True:
        # unwind the spine of cur
        node = cur
        apps = []
        while node[0] == "A":
            apps.append(node)
            node = node[1]
        name = node[1]
        n = ARITY[name]
        if len(apps) < n:
            # weak head normal form. A bare 0/1 (no argument left to take)
            # still performs its output once, then the program halts.
            if name in "01" and not apps:
                out.append(name)
            return "ok", "".join(out)
        if steps >= max_steps:
            return "cap", "".join(out)
        steps += 1
        args = [apps[-1 - i][2] for i in range(n)]
        if name == "k":
            res = args[1]
        elif name == "o":
            res = ["A", args[1], ["A", args[0], args[1]]]
        elif name == "q":
            res = ["A", args[1], ["A", args[0], args[2]]]
        elif name == "r":
            res = ["A", ["A", args[1], args[2]], args[0]]
        elif name in "01":
            out.append(name)
            res = args[0]
        else:  # '?'
            if pos >= len(bits):
                return "ok", "".join(out)
            b = bits[pos]
            pos += 1
            res = args[0] if b == "1" else args[1]
        # Ours: terms are copied, not shared (the blind copy's share=False).
        for outer in reversed(apps[:-n]):
            res = ["A", res, outer[2]]
        cur = res


def programs(seed, count, examples):
    """Yield random terms, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 4)))
        if rng.random() < 0.25:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("`koqr01? x")
            yield "".join(code), stdin
        else:
            yield _term(rng, rng.randint(1, 7)), stdin


def _term(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice("koqr01?")
    return "`" + _term(rng, depth - 1) + _term(rng, depth - 1)
