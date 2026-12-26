"""Model moar cheese :3 from https://esolangs.org/wiki/Moar_cheese_:3 (201115).

A blind reader's copy (2026-12-25), written from the page alone.  Three of our
Decisions are built in: instructions are separated by spaces and newlines
only, and a character outside printable ASCII and newline is an error (the
copy also took tabs and carriage returns as separators, and any character as
a call or an enqueue); ``(()`` and ``())`` are errors (the copy searched for
a parse that made them enqueue a parenthesis); and ``(`` newline ``)`` is an
error, a newline being a separator (the copy enqueued the newline).
"""

# ruff: noqa: C901 -- the blind copy keeps its one parser.

import random
import sys
from collections import deque

# Ours: spaces and newlines separate; nothing else is whitespace.
_WS = " \n"


class _ParseError(Exception):
    pass


def _parse(src):
    n = len(src)
    instr_cache = {}
    seq_cache = {}

    def skip_ws(p):
        while p < n and src[p] in _WS:
            p += 1
        return p

    def term(p, nested):
        return (p < n and src[p] == ")") if nested else p == n

    def instr_ends(p):
        """List of (end, ast) for every instruction parse starting at p."""
        if p in instr_cache:
            return instr_cache[p]
        res = []
        if p < n:
            ch = src[p]
            if ch == "(":
                if p + 1 < n and src[p + 1] == ")":
                    res.append((p + 2, ("deq",)))
                # Ours: ``(()``, ``())`` and ``(`` newline ``)`` are errors.
                if p + 2 < n and src[p + 2] == ")" and src[p + 1] not in "()\n":
                    res.append((p + 3, ("enq", src[p + 1])))
            elif ch != ")" and ch not in _WS:
                res.append((p + 1, ("call", ch)))
                if p + 1 < n and src[p + 1] == "(" and ord(ch) < 128:
                    for k, body in seq_ends(p + 2, nested=True).items():
                        res.append((k + 1, ("def", ch, body)))
        instr_cache[p] = res
        return res

    def seq_ends(i, nested):
        """dict end -> instruction list, for sequences from i to a terminator."""
        key = (i, nested)
        if key in seq_cache:
            return seq_cache[key]
        seq_cache[key] = {}  # guard (cannot recurse to same key: bodies start later)
        out = {}
        start = skip_ws(i)
        if term(start, nested):
            out[start] = []
        # BFS over instruction start positions; parent pointers for paths
        parent = {start: None}
        order = [start]
        qi = 0
        while qi < len(order):
            pos = order[qi]
            qi += 1
            for e, ast in instr_ends(pos):
                q = skip_ws(e)
                if term(q, nested) and q not in out:
                    path = [ast]
                    cur = pos
                    while parent[cur] is not None:
                        prev, past = parent[cur]
                        path.append(past)
                        cur = prev
                    path.reverse()
                    out[q] = path
                if q > e and q not in parent:
                    parent[q] = (pos, ast)
                    order.append(q)
        seq_cache[key] = out
        return out

    top = seq_ends(0, nested=False)
    if n not in top:
        raise _ParseError()
    return top[n]


def _to_bytes(ch):
    o = ord(ch)
    if o < 256:
        return [o]
    return list(ch.encode("utf-8", "surrogatepass"))


def _out(queue):
    b = bytes(queue)
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def run(source, stdin, max_steps):  # noqa: ARG001 -- no input
    """Return ``ok``, ``err`` or ``cap`` and the queue printed at a halt."""
    # Ours: only printable ASCII and newline may appear.
    if any(not " " <= c <= "~" and c != "\n" for c in source):
        return ("err", "")
    try:
        old = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(max(old, 20000))
            prog = _parse(source)
        finally:
            sys.setrecursionlimit(old)
    except (_ParseError, RecursionError):
        return ("err", "")
    except Exception:
        return ("err", "")
    try:
        queue = deque()
        defs = {}
        stack = [[prog, 0]]
        steps = 0
        while stack:
            frame = stack[-1]
            body, idx = frame
            if idx >= len(body):
                stack.pop()
                continue
            if steps >= max_steps:
                return ("cap", "")
            steps += 1
            ins = body[idx]
            frame[1] = idx + 1
            if frame[1] >= len(body):
                stack.pop()  # tail position: drop frame before any call
            op = ins[0]
            if op == "enq":
                queue.extend(_to_bytes(ins[1]))
                continue
            if op == "def":
                defs[ins[1]] = ins[2]
                continue
            if op == "deq":
                if not queue:
                    return ("ok", "")
                name = chr(queue.popleft())
            else:
                name = ins[1]
            code = defs.get(name)
            if code:
                stack.append([code, 0])
        return ("ok", _out(queue))
    except Exception:
        return ("err", "")


_NAMES = "abl0"


def programs(seed, count, examples):
    """Yield random programs over every instruction, and examples with a change."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("()ab01 \n\t")
            yield "".join(code), ""
        else:
            yield _seq(rng, 0), ""


def _seq(rng, depth):
    parts = []
    for _ in range(rng.randint(1, 8)):
        roll = rng.random()
        if roll < 0.3:
            parts.append(f"({rng.choice(_NAMES + ' ')})")
        elif roll < 0.55:
            parts.append("()")
        elif roll < 0.8 and depth < 2:
            parts.append(rng.choice(_NAMES) + "(" + _seq(rng, depth + 1) + ")")
        else:
            parts.append(rng.choice(_NAMES))
    return rng.choice([" ", " ", "\n", "  "]).join(parts)
