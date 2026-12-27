"""Model COD from https://esolangs.org/wiki/COD (195437), after a blind reader's copy.

It was written from the page alone; the readings the interpreter's Decisions
settle are built in, and a case they refuse must be refused on the same tick.
"""

import random

from tests.interpreters.oracle_support import observed

TICKS = 60
_UP, _RIGHT, _DOWN, _LEFT = -1, 1j, 1, -1j  # a cell is row + column * 1j
_NAMES = {_UP: "N", _RIGHT: "E", _DOWN: "S", _LEFT: "W"}
_WATER = "  )(<_+-"


class _Pond:
    """The grid by cell, and the cells that print and read."""

    def __init__(self, source):
        rows = source.split("\n")
        while rows and not rows[-1]:
            rows.pop()
        width = max(map(len, rows), default=0)
        self.cells = {
            r + c * 1j: char
            for r, row in enumerate(rows)
            for c, char in enumerate(row.ljust(width, "~"))
        }
        self.prints, self.reads = set(), set()
        for r in range(len(rows)):
            self._edges(r, 1j, width, "-", self.prints)
        for c in range(width):
            self._edges(c * 1j, 1, len(rows), ".", self.reads)

    def _edges(self, line, step, size, char, found):
        for first in (0, size - 3):
            run = {line + step * (first + k) for k in range(3)}
            if size >= 3 and all(self.cells[at] == char for at in run):
                found.update(run)

    def start(self):
        """Return the cods as (cell, heading, value), or None if refused."""
        if set(self.cells.values()) - set("~ +-)(<_.>"):
            return None
        cods = []
        for at, char in self.cells.items():
            if char == ">":
                ways = [d for d in _NAMES if self.cells.get(at + d, "~") != "~"]
                if len(ways) > 1 and _RIGHT not in ways:
                    return None
                cods.append((at, ways[0] if len(ways) == 1 else _RIGHT, 0))
        return cods

    def around(self, at, heading):
        """Return the open ways ahead and to the sides; off the grid is open."""
        ways = (heading, heading * -1j, heading * 1j)
        return [d for d in ways if self.cells.get(at + d) != "~"]

    def leave(self, at, heading):
        """Return the cell and heading a cod swims to, or None if unsettled."""
        exits = self.around(at, heading)
        if heading in exits and (
            self.cells[at] == "+"
            or (self.cells[at] == ">" and heading == _RIGHT)
            or (at in self.reads and len(exits) == 2)
        ):
            exits = [heading]
        if len(exits) > 1:
            return None
        if not exits and self.cells.get(at - heading) == "~":
            return at, heading
        turn = exits[0] if exits else -heading
        return at + turn, turn

    def land(self, at, heading, value, tokens):
        """Run the cell's command; return a failure, the cods left and any print."""
        char = self.cells.get(at)
        if char is None:
            return "halt", [], []
        if at in self.prints:
            return None, [], [str(value)]
        if at in self.reads:
            if not tokens:
                return "input", [], []
            return None, [(at, heading, int(tokens.pop(0)))], []
        if char == "+":
            ways = self.around(at, heading)
            if len(ways) == 1:
                ways.append(-heading)
            # Copies act in compass order from north, which orders their prints.
            copies = [(at, d, value) for d in _NAMES if d in ways]
            return (None if len(ways) == 2 else "syntax"), copies, []
        if char == "-" or (char == "<" and value == 0):
            return None, [], []
        value += (char == ")") - (char == "(")
        falls = char == "_" and heading == _UP and value
        return None, [(at, _DOWN if falls else heading, value)], []


def _tick(pond, cods, tokens):
    """Return every failure possible this tick, the cods left and the prints."""
    failures, born, printed, landed = set(), [], [], set()
    taken = {at for at, _, _ in cods}
    for was, heading, value in cods:
        move = pond.leave(was, heading)
        if move is None:
            failures.add("syntax")
            continue
        at = move[0]
        if at in landed or (at != was and at in taken):
            failures.add("syntax")
        landed.add(at)
        failure, left, out = pond.land(*move, value, tokens)
        failures |= {failure} - {None}
        born += left
        printed += out
    return failures, born, printed


def predict(source, stdin):
    """Return the failures possible on the last tick and every tick's frame."""
    pond, tokens, output = _Pond(source), stdin.split(), ""
    cods = pond.start()
    if cods is None:
        return {"syntax"}, [(None, False, "")]

    def frame():
        state = sorted((int(a.real), int(a.imag), _NAMES[d], v) for a, d, v in cods)
        return state, not cods, output

    trace = [frame()]
    for _ in range(TICKS):
        if not cods:
            break
        failures, born, printed = _tick(pond, cods, tokens)
        if failures:
            return failures, [*trace, trace[-1]]
        cods = born
        output += "".join(printed)
        trace.append(frame())
    return {None}, trace


def check(factory, source, stdin):
    """Compare every tick's cods and output, and the kind of any failure."""
    failures, expected = predict(source, stdin)
    failure, trace = observed(
        factory, source, stdin, lambda m: sorted(m.state), cap=TICKS, post_halt=0
    )
    assert failure in failures, (source, stdin)
    assert [view[:3] for view in trace] == expected, (source, stdin)
    return failure, trace[-1]


def ponds(seed, count, examples):
    """Yield carved corridors with edge commands, and examples with cells changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = " ".join(str(rng.randint(-3, 4)) for _ in range(rng.randint(0, 4)))
        if rng.random() < 0.3:
            cells = list(rng.choice(examples))
            for _ in range(rng.randint(0, 2)):
                at = rng.randrange(len(cells))
                if cells[at] != "\n":
                    cells[at] = rng.choice("~ +-()<_>.")
            yield "".join(cells), stdin
            continue
        yield _carve(rng), stdin


def _carve(rng):
    high, wide = rng.randint(5, 9), rng.randint(6, 13)
    grid = [["~"] * wide for _ in range(high)]
    start = y, x = rng.randint(1, high - 2), rng.randint(1, wide - 5)
    cut = [start]
    for _ in range(rng.randint(2, 9)):
        dy, dx = rng.choice(((0, 1), (1, 0), (0, -1), (-1, 0)))
        for _ in range(rng.randint(1, 5)):
            b, a = y + dy, x + dx
            if not (0 < b < high - 1 and 0 < a < wide - 1) or grid[b][a] != "~":
                break
            beside = (grid[b + p][a + q] for p, q in ((0, 1), (1, 0), (0, -1), (-1, 0)))
            if sum(ch != "~" for ch in beside) > 1 + (rng.random() < 0.1):
                break
            grid[b][a] = rng.choice(_WATER[:-1] if rng.random() < 0.8 else " ")
            y, x = b, a
            cut.append((b, a))
    b, a = rng.choice(cut)
    for k in range(a, wide):  # a way out, whose run may be longer than three
        grid[b][k] = "-" if k >= wide - rng.choice((3, 3, 4)) else " "
    if rng.random() < 0.5:
        grid[b][a] = "+"
    if rng.random() < 0.4:
        b, a = rng.choice(cut)
        for k in range(min(b + 1, high)):
            grid[k][a] = "."
    grid[start[0]][start[1]] = ">"
    return "\n".join(map("".join, grid))
