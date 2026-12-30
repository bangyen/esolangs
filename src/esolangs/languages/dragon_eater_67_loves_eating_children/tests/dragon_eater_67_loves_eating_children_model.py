"""Model !dragon!eater!67!loves!eating!children! from its wiki page (205909).

https://esolangs.org/wiki/!dragon!eater!67!doesnt~love!eating!children!

A blind reader's copy (2026-12-10), written from the page alone.  Five of our
Decisions are its own readings too: the start queue's parent holds it at the
front, created as ``^`` reaches it; ``:`` enqueues two independent copies;
``;`` enqueues the second queue dequeued first; ``[`` on an empty current
queue is an error; and the page has no I/O, so the outermost queue reached is
the output.

Added for this test, framing only: ``:`` copies in time proportional to the
queue, and a few steps of ``:`` in a loop double it, so a run that has made
``MAX_NODES`` queues reports ``cap`` (ours shares copies and caps on steps).
The output is printed in the package's dump format (2026-12-29): the
outermost queue on a ``Queue:`` line, then ``Pointer:``, the current queue's
depth below it.
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random
from collections import deque

MAX_NODES = 20_000


class _N:
    __slots__ = ("c", "p")

    def __init__(self, p=None):
        self.c = deque()
        self.p = p


def _copy(n, parent):
    root = _N(parent)
    st = [(n, root)]
    while st:
        s, d = st.pop()
        for ch in s.c:
            k = _N(d)
            d.c.append(k)
            st.append((ch, k))
    return root


def _size(n):
    """Count the queues in ``n``, stopping just past ``MAX_NODES``."""
    count, st = 0, [n]
    while st and count <= MAX_NODES:
        count += 1
        st.extend(st.pop().c)
    return count


def _fmt(n):
    out = []
    st = [(n, 0)]
    while st:
        x, i = st.pop()
        if i == 0:
            out.append("[")
        if i < len(x.c):
            st.append((x, i + 1))
            st.append((x.c[i], 0))
        else:
            out.append("]")
    return "".join(out)


def _dump(top, cur):
    depth = 0
    while cur is not top:
        cur, depth = cur.p, depth + 1
    return f"Queue: {_fmt(top)}\nPointer: {depth}\n"


def run(source, stdin, max_steps):
    del stdin  # the language has no input.
    code = [ch for ch in source if ch in "^v!,.:;[]"]
    n = len(code)
    match = {}
    st = []
    for i, ch in enumerate(code):
        if ch == "[":
            st.append(i)
        elif ch == "]":
            if not st:
                return "err", ""
            j = st.pop()
            match[i] = j
            match[j] = i
    if st:
        return "err", ""
    cur = _N()
    top = cur
    pc = 0
    steps = 0
    made = 0
    while pc < n:
        if steps >= max_steps:
            return "cap", _dump(top, cur)
        steps += 1
        ch = code[pc]
        if ch == "^":
            if cur.p is None:
                np = _N()
                np.c.append(cur)
                cur.p = np
                top = np
            cur = cur.p
        elif ch == "v":
            if not cur.c:
                return "err", ""
            cur = cur.c[0]
        elif ch == "!":
            cur.c.append(_N(cur))
        elif ch == ",":
            if not cur.c:
                return "err", ""
            cur.c.popleft()
        elif ch == ".":
            if not cur.c:
                return "err", ""
            cur.c.append(cur.c.popleft())
        elif ch == ":":
            if not cur.c:
                return "err", ""
            x = cur.c.popleft()
            cur.c.append(x)
            made += _size(x)
            if made > MAX_NODES:
                return "cap", ""
            cur.c.append(_copy(x, cur))
        elif ch == ";":
            if len(cur.c) < 2:
                return "err", ""
            a = cur.c.popleft()
            b = cur.c.popleft()
            cur.c.append(b)
            cur.c.append(a)
        elif ch == "[":
            if not cur.c:
                return "err", ""
            if not cur.c[0].c:
                pc = match[pc]
        elif ch == "]":
            pc = match[pc]
            continue
        pc += 1
    return "ok", _dump(top, cur)


def programs(seed, count, examples):
    """Yield random programs over every command, and mutated examples."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("^v!,.:;[] x")
            yield "".join(code), ""
        else:
            head = rng.choice(["!!", "!!!", "!v!!^!", "!v!v!^!^!"])
            yield head + _block(rng, 0), ""


def _block(rng, depth):
    parts = []
    for _ in range(rng.randint(1, 8)):
        choice = rng.choices("!^v,.:;x[", [7, 2, 2.5, 1, 2, 2, 1.2, 0.2, 1.3])[0]
        if choice == "[":
            choice = "[" + _block(rng, depth + 1) + "]" if depth < 3 else "!"
        parts.append(choice)
    return "".join(parts)
