"""Model Tubes from https://esolangs.org/wiki/Tubes (78300).

A blind reader's copy (2026-12-25), written from the page alone.  It agrees
with our three Decisions without building them in: it reads ``╜`` as a
mover (left single, up double), takes input and output as the digits 0-3
with EOF an error, and reads the outside of the grid as a blank, an unknown
character.  The page's error message, the character met, is not program
output, so an ``err`` keeps only what was printed before it.
"""

import random

# direction vectors (dx, dy); priority order right, down, left, up
R, D, L, U = (1, 0), (0, 1), (-1, 0), (0, -1)
PRIORITY = (R, D, L, U)

# mover -> {direction: is_double}
S, W = False, True
MOVERS = {
    "║": {U: W, D: W},
    "═": {L: W, R: W},
    "╒": {D: S, R: W},
    "╓": {D: W, R: S},
    "╔": {D: W, R: W},
    "╕": {D: S, L: W},
    "╖": {D: W, L: S},
    "╗": {D: W, L: W},
    "╘": {U: S, R: W},
    "╙": {U: W, R: S},
    "╚": {U: W, R: W},
    "╛": {U: S, L: W},
    "╜": {U: W, L: S},
    "╝": {U: W, L: W},
    "╞": {U: S, D: S, R: W},
    "╟": {U: W, D: W, R: S},
    "╠": {U: W, D: W, R: W},
    "╡": {U: S, D: S, L: W},
    "╢": {U: W, D: W, L: S},
    "╣": {U: W, D: W, L: W},
    "╤": {L: W, R: W, D: S},
    "╥": {L: S, R: S, D: W},
    "╦": {L: W, R: W, D: W},
    "╧": {L: W, R: W, U: S},
    "╨": {L: S, R: S, U: W},
    "╩": {L: W, R: W, U: W},
    "╪": {U: S, D: S, L: W, R: W},
    "╫": {U: W, D: W, L: S, R: S},
    "╬": {U: W, D: W, L: W, R: W},
    "─": {L: S, R: S},
    "│": {U: S, D: S},
    "┌": {D: S, R: S},
    "┐": {D: S, L: S},
    "└": {U: S, R: S},
    "┘": {U: S, L: S},
    "├": {U: S, D: S, R: S},
    "┤": {U: S, D: S, L: S},
    "┬": {L: S, R: S, D: S},
    "┴": {L: S, R: S, U: S},
    "┼": {U: S, D: S, L: S, R: S},
}
OPERATORS = set("◇◆▶▷◉")


def run(source, stdin, max_steps):
    """Return ``ok``, ``err``, ``eof`` or ``cap`` and the digits printed."""
    out = []
    lines = source.split("\n")
    grid = {}
    start = None
    for y, line in enumerate(lines):
        for x, ch in enumerate(line.rstrip("\r")):
            grid[(x, y)] = ch
            if ch == "▶":
                if start is not None:
                    return "err", ""  # more than one start
                start = (x, y)
    if start is None:
        return "err", ""
    mem = {}
    mx = my = 0
    inp = list(stdin)
    ip = 0
    x, y = start
    dx, dy = R  # leaves the start moving right
    steps = 0
    while True:
        if steps >= max_steps:
            return "cap", "".join(out)
        steps += 1
        x += dx
        y += dy
        ch = grid.get((x, y), " ")
        if ch in OPERATORS:
            if ch == "▷":
                return "ok", "".join(out)
            if ch == "◉":
                mem[(mx, my)] = (mem.get((mx, my), 0) + 1) % 4
            elif ch == "◆":
                out.append(str(mem.get((mx, my), 0)))
            elif ch == "◇":
                while ip < len(inp) and inp[ip] not in "0123":
                    ip += 1
                if ip >= len(inp):
                    return "eof", "".join(out)
                mem[(mx, my)] = int(inp[ip])
                ip += 1
            continue  # move on straight
        branches = MOVERS.get(ch)
        came_from = (-dx, -dy)
        if branches is None or came_from not in branches:
            return "err", "".join(out)  # page: abort, print the char
        exits = [d for d in PRIORITY if d in branches and d != came_from]
        d = exits[mem.get((mx, my), 0) % len(exits)]
        if branches[d]:
            mx += d[0]
            my += d[1]
        dx, dy = d


_GLYPHS = "".join(MOVERS) + "◇◆◉▷"


def programs(seed, count, examples):
    """Yield random grids, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("0011x") for _ in range(rng.randint(0, 6)))
        if rng.random() < 0.25:
            code = list(rng.choice(examples))
            spots = [i for i, c in enumerate(code) if c != "\n"]
            code[rng.choice(spots)] = rng.choice(_GLYPHS + " ▶")
            yield "".join(code), stdin
        else:
            yield _grid(rng), stdin


def _grid(rng):
    """A small grid of movers and operators with one ``▶``."""
    rows, cols = rng.randint(1, 5), rng.randint(2, 7)
    cells = [
        [
            rng.choices([rng.choice(_GLYPHS), "◉", "◆", "◇", " "], [10, 2, 1, 1, 1])[0]
            for _ in range(cols)
        ]
        for _ in range(rows)
    ]
    cells[rng.randrange(rows)][rng.randrange(cols - 1)] = "▶"
    return "\n".join("".join(row) for row in cells)
