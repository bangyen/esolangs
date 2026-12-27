"""Model IRC trench from its esolangs.org page (207309).

The page is "Would you rather read IRC logs while dying in a trench or die in
a trench while reading IRC logs?".  A blind reader's copy (2026-12-19),
written from the page alone.  Four of our readings are built in, where the
page says no more than its instruction table:

* ``!`` ignores whether the layer above is halted (the copy did nothing);
  the page gives ``!`` no condition, where ``^`` has one.
* A skip fired while a layer above 0 executes raises (the copy moved that
  layer's own pointer): those pointers never move by themselves.
* An endless ``!`` chain runs out the budget (the copy never met one: it
  skipped halted layers).
* ``?`` at EOF pushes 0 (the copy stopped with ``eof``).
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random
import sys


class _StopError(Exception):
    def __init__(self, kind):
        self.kind = kind


DIRS = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # right, down, left, up (clockwise)


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the bits printed so far."""
    # The raised limit is restored: left at 10,000 it let the next test's
    # 3,000-deep Shakespeare expression parse (weekly run 51896846788).
    old = sys.getrecursionlimit()
    try:
        return _run(source, stdin, max_steps)
    finally:
        sys.setrecursionlimit(old)


def _run(source, stdin, max_steps):
    out = []
    try:
        lines = source.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        lines = [line.rstrip("\r") for line in lines]
        height = len(lines)
        width = max((len(line) for line in lines), default=0)
        grid = [line.ljust(width) for line in lines]
        stack = []
        inp = [0]
        layers = {}  # n -> [row, col, dir, halted]

        def L(n):
            if n not in layers:
                layers[n] = [0, 0, 0, n != 0]
            return layers[n]

        def move(n):
            s = L(n)
            dr, dc = DIRS[s[2]]
            s[0] += dr
            s[1] += dc
            if not (0 <= s[0] < height and 0 <= s[1] < width):
                raise _StopError("ok")

        def skip(n):
            # Our Decision: a skip above layer 0 raises.
            if n:
                raise _StopError("err")
            move(n)

        def pop():
            return stack.pop() if stack else 0

        def exe(n):
            # Our Decision: an endless ! chain runs out the budget.  Every
            # layer from here up is untouched and sits on the top-left `!`.
            if n > max(layers) and grid[0][0] == "!":
                raise _StopError("cap")
            s = L(n)
            ch = grid[s[0]][s[1]]
            if ch == "!":
                exe(n + 1)
            elif ch == "^":
                if not L(n + 1)[3]:
                    move(n + 1)
            elif ch == "`":
                s[2] = (s[2] + 1) % 4
            elif ch == ",":
                u = L(n + 1)
                if u[3]:
                    u[3] = False
                else:
                    skip(n)
            elif ch == ".":
                u = L(n + 1)
                if u[3]:
                    skip(n)
                else:
                    u[3] = True
            elif ch == "@":
                if n == 0:
                    move(n)
            elif ch == "_":
                if n == 0:
                    raise _StopError("ok")
                s[3] = True
            elif ch == "1":
                stack.append(1)
            elif ch == "0":
                stack.append(0)
            elif ch == "~":
                out.append(str(pop()))
            elif ch == "?":
                if inp[0] >= len(stdin):
                    # Our Decision: EOF pushes 0.
                    stack.append(0)
                    return
                c = stdin[inp[0]]
                inp[0] += 1
                if c not in "01":
                    raise _StopError("err")
                stack.append(int(c))
            elif ch == "#" and pop() == 0:
                skip(n)

        if height == 0 or width == 0:
            return ("ok", "")
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
        L(0)
        steps = 0
        while steps < max_steps:
            steps += 1
            exe(0)
            move(0)
        return ("cap", "".join(out))
    except _StopError as e:
        return (e.kind, "".join(out))
    except Exception:
        return ("err", "".join(out))


def programs(seed, count, examples):
    """Yield random grids over every command, and examples with one change."""
    rng = random.Random(seed)
    chars = "!^`,.@_10~?# x"
    weights = [3, 3, 1.5, 2, 1, 1.2, 0.3, 2, 1.5, 3, 1.5, 1.5, 0.8, 0.1]
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 9)))
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(chars)
            yield "".join(code), stdin
            continue
        width, rows = rng.randint(2, 20), []
        for _ in range(rng.randint(1, 6)):
            size = width if rng.random() < 0.7 else rng.randint(0, width)
            rows.append("".join(rng.choices(chars, weights, k=size)))
        yield "\n".join(rows), stdin
