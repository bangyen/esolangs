r"""Model _@/" from https://esolangs.org/wiki/@/%22 (206378).

A blind reader's copy (2026-12-10), written from the page alone.  It already
read four of our Decisions as we do: a write changes one cell of the plane,
not its copy in every tile; short rows are padded with spaces; ``'`` moves
the IP one extra cell, also when ``\`` executes it; the truth machine stays
unrepaired.  One more is built in: ``\`` on a ``\`` "executes itself
forever, so the state stays put", where the copy made it a no-op; the page
says only "Execute the cell at the data pointer".  An empty program is
refused, as our Errors section says; the copy ran one blank cell.

``-`` draws from ``coin``, which returns ``True`` to turn; a run with no
coin and a ``-`` to execute is ``err``.
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random

D = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def run(source, stdin, max_steps, coin=None):
    """Return ``ok``, ``eof``, ``err`` or ``cap`` and the output."""
    rows = source.split("\n")
    width = max(len(r) for r in rows)
    if not width:
        return "err", ""
    rows = [r.ljust(width) for r in rows]
    height = len(rows)
    over = {}

    def get(x, y):
        k = (x, y)
        if k in over:
            return over[k]
        return rows[y % height][x % width]

    ip = [0, 0, 0]  # x, y, dir
    dp = [0, 0, 0]
    out = []
    inp = list(stdin)
    st = {"steps": 0, "status": None, "skip": False, "stay": False}

    def ex(c, depth):
        if c == "`":
            ip[2] = (ip[2] + 1) % 8
        elif c == "~":
            dp[2] = (dp[2] + 1) % 8
        elif c == "^":
            dx, dy = D[dp[2]]
            dp[0] += dx
            dp[1] += dy
        elif c == "/":
            dx, dy = D[dp[2]]
            a = (dp[0], dp[1])
            b = (dp[0] + dx, dp[1] + dy)
            va, vb = get(*a), get(*b)
            over[a] = vb
            over[b] = va
        elif c == "\\":
            t = get(dp[0], dp[1])
            if t == "\\":
                # Our Decision: it executes itself forever, the state stays put.
                st["stay"] = True
            else:
                ex(t, depth + 1)
        elif c == ",":
            if not inp:
                st["status"] = "eof"
                return
            over[(dp[0], dp[1])] = inp.pop(0)
        elif c == ".":
            out.append(get(dp[0], dp[1]))
        elif c == "|":
            dx, dy = D[dp[2]]
            if get(dp[0] + dx, dp[1] + dy) == get(dp[0], dp[1]):
                dp[2] = (dp[2] + 1) % 8
        elif c == "-":
            if coin is None:
                st["status"] = "err"
            elif coin():
                ip[2] = (ip[2] + 1) % 8
        elif c == "'":
            st["skip"] = True
        elif c == "_":
            st["status"] = "halt"

    while True:
        st["steps"] += 1
        ex(get(ip[0], ip[1]), 0)
        if st["status"]:
            break
        n = 1
        if st["skip"]:
            st["skip"] = False
            n = 2
        if st["stay"]:
            n = 0
        dx, dy = D[ip[2]]
        # skip moves two steps in the current direction (a turn made by the
        # skipped-over instruction is not executed)
        ip[0] += dx * n
        ip[1] += dy * n
        if st["steps"] >= max_steps:
            st["status"] = "limit"
            break
    kind = {"halt": "ok", "limit": "cap"}.get(st["status"], st["status"])
    return kind, "".join(out)


def programs(seed, count, examples, *, coin=False):
    """Yield random tiles, and examples with a character changed.

    Without ``coin`` no program holds a ``-``.
    """
    rng = random.Random(seed)
    alphabet = "`~^/\\,.|'_ 01x`~^." + ("---" * coin)
    for _ in range(count):
        stdin = "".join(rng.choices("01", k=rng.randint(0, 6)))
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(alphabet)
            yield "".join(code), stdin
            continue
        h, w = rng.randint(1, 4), rng.randint(1, 8)
        rows = (
            "".join(rng.choice(alphabet) for _ in range(rng.randint(1, w)))
            for _ in range(h)
        )
        yield "\n".join(rows), stdin
