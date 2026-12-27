r"""A lookup that sums the raw input characters in one accumulator.

The weighted lookup spends about 49 ``-`` an input taking its ``'0'`` to 0 in
the walking cell.  Here every input is read into ONE fixed cell ``R`` instead,
and a ring moves it into the accumulator ``A`` with its weight, ``A += w*c``
for ``c`` 48 or 49.  One multiply ring then takes ``48*sum(w) + low`` off ``A``
(``a`` rounds of ``b``, then the rest), so ``A`` is the row's sum less the
lowest.  A nested ring walks ``A`` along a table whose answers sit in the odd
cells (-1 for a one, -2 for a zero) and whose even cells are preset to -1:
each step the -1 under ``A``'s new home is the count's decrement.  Every
written cell but the answer ends negative, so the dump prints the answer
alone.

The parts are laid as a snake ``W`` columns wide; a ring (``}`` body ``#v)``
over its return row) never splits.  Widths up to 139 and the multiply ring's
round sizes in :data:`_ROUNDS` are a fixed candidate list; the least area
wins, the first on a tie.  A table of ``m`` sums takes ``O(m^2)`` walk steps,
so the route serves only ``m^2 <= 4T``.
"""

from esolangs.generation.grid import grid_rank
from esolangs.generation.projection import read_at, readings, signed_sum

__all__ = ["accumulated"]

_TURN = {1: "}", -1: "{"}
#: The multiply ring's round sizes tried (``K // b`` rounds of ``b``).
_ROUNDS = (4, 5, 6, 7, 8, 10, 12, 16, 20, 24, 32, 48)
#: Widths tried run from the widest part up to, not including, this.
_WIDEST = 140
#: The walk's inner ring and the steps after it.
_INNER, _TAIL = "->>+<<", "->>"

_Token = tuple[str, str]


class _OverlapError(Exception):
    """Two parts claim one cell, or a part leaves the grid."""


def _change(k: int) -> str:
    return "+" * k if k > 0 else "-" * -k


class _Grid:
    """Cells written once each; a dry grid tracks only its extent."""

    def __init__(self, *, dry: bool) -> None:
        self.cells: dict[tuple[int, int], str] | None = None if dry else {}
        self.rows = self.cols = 0

    def run(self, r: int, c: int, text: str, step: int = 1) -> int:
        """Write ``text`` from ``(r, c)`` going ``step``; blanks are skipped."""
        if self.cells is None:
            first = len(text) - len(text.lstrip(" "))
            last = len(text.rstrip(" ")) - 1
            if last >= 0:
                ends = (c + step * first, c + step * last)
                if min(ends) < 0:
                    raise _OverlapError
                self.rows = max(self.rows, r + 1)
                self.cols = max(self.cols, max(ends) + 1)
            return c + step * len(text)
        for ch in text:
            if ch != " ":
                if (r, c) in self.cells or c < 0:
                    raise _OverlapError
                self.cells[r, c] = ch
                self.rows = max(self.rows, r + 1)
                self.cols = max(self.cols, c + 1)
            c += step
        return c

    def ring(self, r: int, c: int, body: str, step: int = 1) -> int:
        """While the cell: ``body``, its return on the row below."""
        end = self.run(r, c, _TURN[step] + " " * (len(body) - 1) + "#v)", step)
        self.run(r + 1, end - 2 * step, _TURN[-step] + body + "^", -step)
        return end

    def walk(self, r: int, c: int, step: int = 1) -> int:
        """While A: (while A: A-, >>+<<), then - >>; the inner return two rows down."""
        span = len(_INNER) + 3 + len(_TAIL)
        end = self.run(r, c, _TURN[step] + " " * (span - 1) + "#v)", step)
        down = end - 2 * step
        self.run(r + 1, down, _TURN[-step], -step)
        at = self.ring(r + 1, down - step, _INNER, -step)
        at = self.run(r + 1, at, _TAIL, -step)
        self.run(r + 1, at, "^", -step)
        return end

    def render(self) -> str:
        assert self.cells is not None
        lines = [[" "] * self.cols for _ in range(self.rows)]
        for (r, c), ch in self.cells.items():
            lines[r][c] = ch
        return "\n".join("".join(line).rstrip() for line in lines)


def _tokens(
    weights: list[int], low: int, outputs: str, rounds: tuple[int, int]
) -> list[_Token]:
    """The program as straight runs, rings and the walk, in beam order."""
    m = len(outputs)
    table = ""
    for k in range(m - 1, -1, -1):
        table += ("-" if outputs[k] == "1" else "--") + "<" + ("-<" if k else "")
    tokens = [("s", table + "<")]  # A, then left to R
    for w in weights:
        tokens.append(("s", ","))
        if w:
            tokens.append(("ring", "->" + _change(w) + "<"))
    if not weights[-1]:
        tokens.append(("ring", "-"))  # the last read is ignored: empty R
    total = 48 * sum(weights) + low
    count, size = rounds
    sign = 1 if total > 0 else -1
    rest = abs(total)
    if count:
        tokens.append(("s", "+" * count))
        tokens.append(("ring", "->" + _change(-sign * size) + "<"))
        rest -= count * size
    tokens.append(("s", "->" + _change(-sign * rest)))
    tokens.append(("walk", "->++x"))
    return tokens


def _width(token: _Token) -> int:
    kind, text = token
    if kind == "s":
        return 1
    if kind == "ring":
        return len(text) + 3
    return 15 + len(text)


def _layout(tokens: list[_Token], width: int, *, dry: bool) -> _Grid | None:
    """Snake ``tokens`` ``width`` columns wide; None where a part cannot fit."""
    g = _Grid(dry=dry)
    g.run(0, 0, " }}}")
    g.run(1, 0, "|o^")
    g.run(2, 0, " _")
    r, c, step = 0, 4, 1

    def left(row: int) -> int:
        return 2 if row <= 2 else 0

    def room() -> int:
        return (width - 1) - c if step == 1 else c - left(r)

    def turn() -> None:
        nonlocal r, c, step
        edge = width - 1 if step == 1 else left(r)
        g.run(r, edge, "v")
        r += 2
        g.run(r, edge, _TURN[-step])
        step = -step
        c = edge + step

    for kind, text in tokens:
        if kind == "s":
            i = 0
            while i < len(text):
                if room() < 1:
                    turn()
                k = min(room(), len(text) - i)
                c = g.run(r, c, text[i : i + k], step)
                i += k
            continue
        need = _width((kind, text))
        if room() < need:
            turn()
            if room() < need:
                return None
        if kind == "ring":
            c = g.ring(r, c, text, step)
        else:
            c = g.run(r, g.walk(r, c, step), text, step)
    return g


def _rounds(total: int) -> list[tuple[int, int]]:
    total = abs(total)
    return [(0, 0)] + [(total // b, b) for b in _ROUNDS if total // b]


def _route(truth_table: str, used: list[int], n: int) -> str | None:
    answers = read_at(truth_table, used, n)
    k = len(used)
    signed = signed_sum(answers, k)
    if signed is None and k >= 8:
        return None  # a row number's 2^k sums: the run lengths win there
    if signed is None:
        weights_used = [1 << (k - 1 - i) for i in range(k)]
        low, outputs = 0, answers
    else:
        weights_used = list(signed.weights)
        low, outputs = signed.low, signed.outputs
    if len(outputs) ** 2 > 4 << n:
        return None  # the walk's O(m^2) steps stay within O(T)
    by_input = dict(zip(used, weights_used, strict=True))
    weights = [by_input.get(i, 0) for i in range(n)]
    total = 48 * sum(weights) + low
    # Every candidate's extent first; only the least area is drawn, in
    # candidate order, so the first layout of least rank wins.
    sized: list[tuple[int, list[_Token], int]] = []
    for rounds in _rounds(total):
        tokens = _tokens(weights, low, outputs, rounds)
        widest = max(_width(token) for token in tokens) + 3
        for width in range(max(widest, 8), _WIDEST):
            try:
                extent = _layout(tokens, width, dry=True)
            except _OverlapError:
                continue
            if extent is not None:
                sized.append((extent.rows * extent.cols, tokens, width))
    for area in sorted({item[0] for item in sized}):
        drawn = []
        for _, tokens, width in (item for item in sized if item[0] == area):
            try:
                grid = _layout(tokens, width, dry=False)
            except _OverlapError:
                continue
            assert grid is not None
            drawn.append(grid.render())
        if drawn:
            return min(drawn, key=grid_rank)
    return None


def accumulated(truth_table: str, n: int) -> str | None:
    """Return the least-rank accumulator lookup over the readings, or None."""
    programs = [_route(truth_table, used, n) for used in readings(truth_table, n)]
    built = [program for program in programs if program is not None]
    return min(built, key=grid_rank) if built else None
