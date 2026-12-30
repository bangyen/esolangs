"""Model 2D-Reverse from https://esolangs.org/wiki/2D-Reverse (68872).

A blind reader's copy (2026-12-10), written from the page alone.  One of our
documented readings is built in: a second ``$`` is refused (our Errors; the
copy started at the first and ran the others as no-ops).  The page says only
"``$`` = Program starts here".  The copy's printout, the two cells under the
memory pointers, matched our Decision then; the Decision now prints both
memory spaces whole (2026-12-29), so the copy's printout at ``@`` is
rewritten to that format: its state and steps are the blind reader's.
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random


def run(source, stdin, max_steps):  # noqa: ARG001 -- the page has no input
    """Return ``ok``, ``err`` or ``cap`` and the two cells printed at ``@``."""
    src = source.replace("\r\n", "\n")
    lines = src.split("\n")
    if len(lines) > 1 and lines[-1] == "":
        lines.pop()
    w = max((len(line) for line in lines), default=0)
    grid = [line.ljust(w) for line in lines]
    h = len(grid)
    valid = set("\\/12$@sX+=xC.; ")
    start = None
    for r in range(h):
        for c in range(w):
            ch = grid[r][c]
            if ch not in valid:
                return ("err", "")
            # Our reading: exactly one `$`.
            if ch == "$" and start is not None:
                return ("err", "")
            if ch == "$":
                start = (r, c)
    if start is None:
        return ("err", "")
    step = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
    move = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
    slash = {"E": "N", "N": "E", "W": "S", "S": "W"}  # '/'
    back = {"E": "S", "S": "E", "W": "N", "N": "W"}  # '\'
    mem = [{}, {}]
    ptr = [(0, 0), (0, 0)]
    r, c = start
    d = "E"
    steps = 0
    while True:
        if steps >= max_steps:
            return ("cap", "")
        steps += 1
        ch = grid[r][c]
        if ch == "@":
            out = ""
            for i in (0, 1):
                cells = {p for p, v in mem[i].items() if v != (0, 0)} | {ptr[i]}
                shown = []
                for p in sorted(cells, key=lambda p: (-p[1], p[0])):
                    v = mem[i].get(p, (0, 0))
                    cell = f"({p[0]},{p[1]})=({v[0]},{v[1]})"
                    shown.append(f"[{cell}]" if p == ptr[i] else cell)
                out += f"Memory {i + 1}: " + " ".join(shown) + "\n"
            out += f"Direction: {d}\n"
            return ("ok", out)
        if ch == "/":
            d = slash[d]
        elif ch == "\\":
            d = back[d]
        elif ch in "12":
            i = int(ch) - 1
            dx, dy = move[d]
            ptr[i] = (ptr[i][0] + dx, ptr[i][1] + dy)
        elif ch == "s":
            a = mem[0].get(ptr[0], (0, 0))
            b = mem[1].get(ptr[1], (0, 0))
            mem[0][ptr[0]] = b
            mem[1][ptr[1]] = a
        elif ch == "X":
            v = mem[0].get(ptr[0], (0, 0))
            d = slash[d] if v == (0, 0) else back[d]
        elif ch == "x":
            v = mem[0].get(ptr[0], (0, 0))
            d = back[d] if v[0] == 0 else slash[d]
        elif ch == "+":
            v = mem[0].get(ptr[0], (0, 0))
            dx, dy = move[d]
            mem[0][ptr[0]] = (v[0] + dx, v[1] + dy)
        elif ch == "=":
            v = mem[0].get(ptr[0], (0, 0))
            u = mem[1].get(ptr[1], (0, 0))
            mem[0][ptr[0]] = (v[0] ^ u[0], v[1])
        elif ch == "C":
            v = mem[0].get(ptr[0], (0, 0))
            if d == "E":
                mem[0][ptr[0]] = (v[1], -v[0])
            elif d == "W":
                mem[0][ptr[0]] = (-v[1], v[0])
        elif ch == ";":
            dr, dc = step[d]
            rr, cc = r, c
            n = h if dr else w
            for _ in range(n):
                rr = (rr + dr) % h
                cc = (cc + dc) % w
                if grid[rr][cc] == ";":
                    break
            # rr,cc is the next ';' (this one after a full wrap); land past it
            r, c = rr, cc
        r = (r + step[d][0]) % h
        c = (c + step[d][1]) % w


_CELLS = "/\\12sX+=xC;. @"
_WEIGHTS = (2, 2, 2, 2, 2, 1.5, 6, 2, 1.5, 2, 0.8, 2, 2, 2)


def programs(seed, count, examples):
    """Yield random grids over every command, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.15:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(_CELLS + "$*\n")
            yield "".join(code), ""
            continue
        w, h = rng.randint(3, 12), rng.randint(1, 6)
        grid = [
            rng.choices(
                _CELLS, _WEIGHTS, k=w if rng.random() < 0.8 else rng.randint(1, w)
            )
            for _ in range(h)
        ]
        row = rng.choice(grid)
        row[rng.randrange(len(row))] = "$"
        code = "\n".join(map("".join, grid))
        if rng.random() < 0.04:
            i = rng.randrange(len(code))
            code = code[:i] + rng.choice("$*q@") + code[i + 1 :]
        yield code, ""
