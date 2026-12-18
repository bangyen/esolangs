"""B-tapemark's cells, steps and written bits: the least-area layout."""

from math import isqrt

from esolangs.generation.projection import WeightedLookup
from esolangs.languages.b_tapemark.generator import _b_tapemark_2d, grid_row_bits

_STAGE = (
    "|/    \\",
    "*\\-|\\ 0",
    "\\   | |",
    "\\|*%/ \\|\\",
    "    /",
    "/   /*  /",
    "|",
)
_STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))
_MIRROR = {"\\": (1, 0, 3, 2), "/": (3, 2, 1, 0)}


def _wide(n: int, m: int | None = None) -> tuple[int, int, int]:
    """(characters, widest row, rows) of the wide layout, m essential inputs."""
    t = 1 << (n if m is None else m)
    rows = 9 * n + 3
    chars = (
        (2 * n + 1) * (n + 3)
        + (3 * t + n + 4)
        + 7 * n * (n + 3)
        + 39 * n
        + 2 * (t - 1)
        + (n + 2)
        + rows
        - 1
    )
    return chars, max(3 * t + n + 4, n + 11 + t // 2), rows


def _weights(n: int, m: int) -> list[int]:
    """Stage weights: m essential inputs by place value, then n - m ignored."""
    return [1 << (m - 1 - i) for i in range(m)] + [0] * (n - m)


def _fold(n: int, c: int, r: int, m: int | None = None) -> tuple[int, int, int]:
    """(characters, widest row, rows) of T/c strips of c entries, runs of r.

    ``m`` essential inputs weigh 2^(m-1-i); the other n - m weigh 0.
    """
    m = n if m is None else m
    t = 1 << m
    strips = -(-t // c)
    chars = (2 * n + 1) * (n + 3) + (2 * strips - 1) * (3 * c + n + 5) + (n + 2)
    rows = (2 * n + 1) + (2 * strips - 1) + 1
    width = max(3 * c + n + 5, n + 3)
    for w in _weights(n, m):
        folds = -(-w // r) or 1
        x, k = (
            (41 + 2 * w, 7) if folds == 1 else (11 + 18 * folds + 2 * w, 2 * folds + 3)
        )
        chars += x + k * (n + 3)
        rows += k
        width = max(width, n + 12 + min(w, r))
    return chars + rows - 1, width, rows


def _two_d_parts(n: int, m: int) -> dict[str, int]:
    """The 2D layout's shape when m of n inputs are essential.

    Its ignored inputs read last, which leaves the south walks least room
    to climb.  A walk of w >= 4 climbs u = min(w - 3, 7) blank rows at the
    first row stage, under one stage, and min(w - 3, 2) after, under the
    previous walk's turn; its stage grows w - 3 - u rows.  The exit walk
    of half_r runs beside the stages, two columns further out when it
    would reach the last climb, unless below them is smaller.
    """
    a = grid_row_bits(m)
    b = m - a
    rows, cols = 1 << a, 1 << b
    half_r = rows // 2
    cx = min(-5, cols - n - 1)
    south = [1 << (a - 1 - k) for k in range(1, a)]
    rise = [min(w - 3, 7 if k == 0 else 2) for k, w in enumerate(south)]
    grow = [
        w - 3 - u if u > 0 else max(0, w - 2) for w, u in zip(south, rise, strict=True)
    ]
    chain = 7 * n + sum(grow)
    high = max(3 * cols + 2, cx + cols + (13 if rise[0] > 0 else 11))
    below = (high - cx + 1, rows + chain + half_r + 5)
    risen = [k for k, u in enumerate(rise) if u > 0]
    floor = 7 * risen[-1] + 7 + sum(grow[: risen[-1]]) + 5 if risen else 0
    bottom = max(chain, half_r + 2)
    bump = 2 * (bottom - half_r - 2 < floor)
    beside = (max(high, cx + cols + 13 + bump) - cx + 1, rows + bottom + 4)
    side = beside[0] * beside[1] < below[0] * below[1]
    width, height = beside if side else below
    return {
        "width": width,
        "height": height,
        # The all-zero row's extra commands over the old stacked layout.
        "detour": sum(2 * cols + u + 5 for u in rise if u > 0)
        + (cols + 10 + bump + chain - bottom + half_r + 4 if side else 0),
    }


def _two_d(n: int, m: int) -> tuple[int, int, int]:
    """(characters, widest row, rows) of the 2D data-grid layout."""
    a = grid_row_bits(m)
    rows, cols = 1 << a, 1 << (m - a)
    parts = _two_d_parts(n, m)
    chars = 3 * (1 << m) + 4 * rows + 2 * cols + 10 * n + rows // 2
    return chars, parts["width"], parts["height"]


def _candidates(
    n: int, m: int, *, half: bool = False
) -> list[tuple[str, int, int, tuple[int, int, int]]]:
    """Shipped candidates in order: wide, closed-form folds, then 2D.

    ``half`` gives a constant half's instead: the lookup of the other T/2
    entries, m - 1 essential inputs, folding at T/2's copy lengths, with
    one row more for the lead stage's exit (measured 27x119 against
    27x118 at n=7, m=6, c=5) and no 2D layout.
    """
    t = 1 << (n - half)
    e = m - half
    wide = _wide(n, e)
    out = [("wide", 0, 0, (wide[0], wide[1], wide[2] + half))]
    span = 18 * n - 9
    best = (span + isqrt(span * span + 48 * t)) // 6
    area_copy = max(5, isqrt(104 * t // (63 * n)))
    for c in {best, best * 17 // 20, area_copy}:
        r = max(1, 3 * c - 12)
        if c < 1 << e:
            chars, width, rows = _fold(n, c, r, e)
            out.append(("fold", c, r, (chars, width, rows + half)))
    if m >= 4 and not half:
        out.append(("two_d", 0, 0, _two_d(n, m)))
    return out


def _cells(n: int, _: str) -> int:
    """Unary counted area, then the least area over essential counts m."""
    if n == 1:
        return 9 * 14
    if n == 2:
        return 308  # exhaustive over all 16 tables (0010)
    return max(
        min(w * h for *_, (_, w, h) in _candidates(n, m)) for m in range(1, n + 1)
    )


def _steps_for(n: int, m: int, *, half: bool = False) -> int:
    """Commands of the all-zero row when m of n inputs are essential.

    The shipped layout is the least (area, characters) candidate, a function
    of n and m alone -- and, with ``half``, of a constant half on the
    leading essential input, which also races :func:`_candidates`'s
    ``half`` layouts.  Its row 0 is longest: a stage's one-side is shorter
    than the zero-side walk of its weight, two commands a cell.  Wide
    4T + 42n + 5 (T = 2^m); a fold of S strips
    of c entries with runs of r is T + 6Sc + 8S - 3c + 44n - 2, plus 4f - 6
    for each stage whose weight breaks into f >= 2 runs.  A constant
    half's layout walks m - 1 essential inputs one command shorter: its
    lead stage exits rather than walking.
    """
    rank = [(k, False) for k in _candidates(n, m)]
    if half:
        rank += [(k, True) for k in _candidates(n, m, half=True)]
    (name, c, r, _), lead = min(
        rank, key=lambda kv: (kv[0][3][1] * kv[0][3][2], kv[0][3][0])
    )
    e = m - lead
    t = 1 << e
    if name == "wide":
        return 4 * t + 42 * n + 5 - lead
    if name == "two_d":
        a = grid_row_bits(m)
        b = m - a
        rows, cols = 1 << a, 1 << b
        half_r = rows // 2
        sx = min(-4, 3 * cols - 1 - (2 * cols - 1 + n))
        climb = 2 * n + half_r
        sum_extra = sum(max(0, (1 << (a - 1 - k)) - 2) for k in range(1, a))
        return (
            2 * t
            + 12 * half_r
            + 9 * cols
            - sx
            + 2 * climb
            + 37 * n
            + sum_extra
            + 15
            + _two_d_parts(n, m)["detour"]
        )
    strips = -(-t // c)
    runs = (-(-w // r) for w in _weights(n, e))
    return (
        t
        + 6 * strips * c
        + 8 * strips
        - 3 * c
        + 44 * n
        - 2
        - lead
        + sum(4 * f - 6 for f in runs if f >= 2)
    )


def _steps(n: int, _: str) -> int:
    """E: the longest all-zero row over the essential counts m (T > n entries).

    Fewer essential inputs mean fewer table entries but still a stage each
    for the ignored ones, so maximize over the essential counts, with and
    without a constant half (n=7's ``01`` then zeros ran 912 commands in a
    constant half's fold, against 762 in the full 2D grid).  A
    symmetric table may take the counted narrow layout, whose longest row
    is 50n + 24 commands (n + 1 answers, unit stages); it wins at n <= 2.
    """
    positional = max(
        _steps_for(n, m, half=half)
        for m in range(1, n + 1)
        if 1 << m > n
        for half in (False, True)[: 1 + (m >= 2)]
    )
    return max(positional, 50 * n + 24)


def _bits(v: int) -> int:
    """Bits the snapshot counts for an int: its length (1 for 0), 1 more if negative."""
    return (v.bit_length() or 1) + (v < 0)


def _mark(x: int, y: int) -> int:
    """A cell of either grid: its character and its two coordinates."""
    return 8 + _bits(x) + _bits(y)


def _width_prefix(stop: int) -> int:
    """Discrete integral of signed-coordinate widths from zero to stop."""
    if stop < 0:
        return -(_width_prefix(1 - stop) - 1 - stop)
    if stop == 0:
        return 0
    bits = (stop - 1).bit_length()
    return stop * bits - (1 << bits) + 2


def _strips(x: int, y: int, width: int, rows: int = 1) -> int:
    """Charge width adjacent cells in each of rows spaced two apart."""
    xbits = _width_prefix(x + width) - _width_prefix(x)
    if rows == 1:
        return xbits + width * (8 + _bits(y))
    # Repeated strips start above y=1, so bl(y+2j) = 1+bl(y//2+j).
    half = y // 2
    ybits = rows + _width_prefix(half + rows) - _width_prefix(half)
    return rows * (8 * width + xbits) + width * ybits


def _stage_marks(x: int, y: int, extra: int) -> dict[tuple[int, int], str]:
    return {
        (x + col, y + row + (extra if row >= 4 else 0)): char
        for row, line in enumerate(_STAGE)
        for col, char in enumerate(line)
        if char != " "
    }


def _grid_charge(n: int, c: int, r: int) -> tuple[int, int, int]:
    """Program-cell bits, copy origin x and last stage y of the selected layout."""
    t = 1 << n
    climb, y = n + 2, 2 * n + 1
    width = c or t
    east = climb + 3 * width + (2 if c else 1)
    full, rest = divmod(t, width)
    links = (t - 1) // width
    grid = _strips(east - 3 * width, y, 3 * width, full)
    grid += _strips(east - 3 * rest, y + 2 * full, 3 * rest)
    if links:
        grid += sum(
            _strips(x, row, 1, links)
            for x, row in (
                (climb + 1, y),
                (climb + 1, y + 1),
                (east, y + 1),
                (east, y + 2),
            )
        )
    last = y + 2 * links
    grid += _mark(climb, last) + _strips(1, climb, 2 * n)
    grid += _mark(climb, 0) + _mark(climb - 1, 0)
    top = last + 1
    start = climb + (9 if c else 8)
    for level in range(n):
        weight = 1 << (n - 1 - level)
        stride = r or weight
        regular, remaining = divmod(weight - 1, stride)
        extra = max(0, 2 * regular - 2)
        grid += sum(_mark(*p) for p in _stage_marks(climb - 1, top, extra))
        if regular:
            grid += _strips(start, top + 1, stride + 1, regular)
            grid += sum(
                _strips(x, row, 1, regular)
                for x, row in (
                    (start + stride, top + 2),
                    (start - 1, top + 2),
                    (start - 1, top + 3),
                )
            )
        grid += _strips(start, top + 1 + 2 * regular, remaining + 2)
        grid += _mark(start + remaining + 1, top + 4 + extra)
        top += 7 + extra
    return grid + _strips(0, top, climb), east, top - 7


def _exit_grid(n: int, top: int, *, folded: bool) -> dict[tuple[int, int], str]:
    """The weight-one last stage and the westward printing tail."""
    x = n + 1
    cells = _stage_marks(x, top, 0)
    start = x + (10 if folded else 9)
    cells[start, top + 1] = "|"
    cells[start + 1, top + 1] = "\\"
    cells[start + 1, top + 4] = "/"
    for i, char in enumerate("!+" + "|" * (n - 1) + "/"):
        cells[i, top + 7] = char
    return cells


def _tail(
    cells: dict[tuple[int, int], str],
    at: tuple[int, int],
    pointer: tuple[int, int],
    digit: str,
) -> int:
    """Most bits of marks written and positions on the last stage's way out.

    The beam enters the stage at ``at`` heading down with the mark pointer
    at ``pointer``; ``digit`` is the input it reads.  The commands are the
    interpreter's: ``|`` steps the data pointer, ``*`` copies the cell it
    skips onto a blank data cell, ``-`` reads into one, a digit heading
    vertically swaps grids when the data cell equals it, ``%`` swaps on a
    mark, ``!`` halts.
    """
    grids = [cells, {}]
    where = [at, pointer]
    swapped, heading, written, peak = 0, 1, 0, 0
    pending = [digit]
    while (cmd := grids[swapped].get(where[swapped], " ")) != "!":
        other = 1 - swapped
        under = grids[other].get(where[other], " ")
        if cmd in _MIRROR:
            heading = _MIRROR[cmd][heading]
        elif cmd == "-" and under == " ":
            grids[other][where[other]] = pending.pop()
            written += _mark(*where[other])
        elif cmd == "*":
            x, y = where[swapped]
            where[swapped] = x + _STEP[heading][0], y + _STEP[heading][1]
            skipped = grids[swapped].get(where[swapped], " ")
            if under == " " and skipped != " ":
                grids[other][where[other]] = skipped
                written += _mark(*where[other])
        elif cmd == "|":
            x, y = where[other]
            where[other] = x + _STEP[heading][0], y + _STEP[heading][1]
        elif (cmd == "%" and under != " ") or (
            cmd.isdigit() and heading % 2 == 1 and under == cmd
        ):
            swapped = other
        x, y = where[swapped]
        where[swapped] = x + _STEP[heading][0], y + _STEP[heading][1]
        peak = max(
            peak,
            written
            + sum(_bits(v) for p in where for v in p)
            + _bits(swapped)
            + _bits(heading)
            + 1,
        )
    return peak


def _workspace_2d(n: int) -> int:
    """Peak workspace bits of the 2D data-grid layout over every row.

    Stage k's marks sit at x = x0 + k + (weights of zero bits 0 and a..k-1),
    y = y0 + 2k + (south weights of zero bits 1..min(k, a)-1): x stays
    positive and y negative, so zero x-bits widen every later mark and
    pointer.  The y-bits are not monotone once the exit walks south past
    y = 0, so all 2^(a-1) of them are walked.  At n=9 and n=10 the
    all-ones row was 12 and 15 bits short of row 0b0111...0.
    """
    a = grid_row_bits(n)
    b = n - a
    rows, cols = 1 << a, 1 << b
    half_r = rows // 2
    prog = _b_tapemark_2d(
        WeightedLookup(tuple(1 << (n - 1 - i) for i in range(n)), "0" * (1 << n))
    )
    assert prog is not None
    lines = prog.splitlines()
    # The start arrow occupies no program cell.
    cells = {
        (x, y): ch
        for y, line in enumerate(lines)
        for x, ch in enumerate(line)
        if ch not in " ><^v"
    }
    grid_bits = sum(_mark(*p) for p in cells)
    cx = min(-5, cols - n - 1)
    start_x = 3 * cols - cx
    data_bits = sum(
        _strips(start_x - cols + 1, y, 2 * cols) for y in range(1, half_r + 1)
    )
    # The last stage's stencil starts two columns in: its top row is the
    # lowest ``|/`` there, whether the exit walk runs below or beside it.
    at = max((2, y) for y, line in enumerate(lines) if line[2:4] == "|/")
    worst = 0
    for south in range(1 << max(0, a - 1)):
        xd = start_x - (cols - 1) - n
        yd = 1 - (2 * n + half_r)
        marks = 0
        for k in range(n - 1):
            marks += _mark(xd, yd) + _mark(xd, yd + 1) + _mark(xd + 1, yd + 1)
            we = cols if k == 0 else (1 << (n - 1 - k) if k >= a else 0)
            ws = 1 << (a - 1 - k) if 1 <= k < a and south >> (k - 1) & 1 else 0
            xd += 1 + we
            yd += 2 + ws
        for digit in "01":
            worst = max(worst, marks + _tail(cells, at, (xd, yd), digit))
    return grid_bits + data_bits + worst + n.bit_length()


def _workspace(n: int, _: str) -> int:
    """Peak configuration plus input cursor; see b-tapemark-workspace.md."""
    if n == 1:
        return 746  # Both counted unary tables attain it on either row.
    if n == 2:
        return 1384  # exhaustive over all 16 tables (0001)
    t = 1 << n
    name, c, r, _ = min(_candidates(n, n), key=lambda k: (k[3][1] * k[3][2], k[3][0]))
    if name == "two_d":
        return _workspace_2d(n)
    grid, x0, top = _grid_charge(n, c, r)
    y0 = 2 * n + 1
    table = _strips(x0 - t + 1, y0, t)
    cells = _exit_grid(n, top, folded=bool(c))
    # Beyond eight inputs the leftmost folded prefix, or rightmost wide
    # prefix, dominates every previous mark and every final-stage position.
    prefixes = range(t // 2) if n <= 8 else (t // 2 - 1 if c else 0,)
    worst = 0
    for prefix in prefixes:
        x, marks = x0 - t, 0
        for s in range(n - 1):
            y = 1 + 2 * s
            marks += _mark(x, y) + _mark(x, y + 1) + _mark(x + 1, y + 1)
            weight = 1 << (n - 1 - s)
            x += 1 + (0 if (prefix << 1) & weight else weight)
        for digit in "01":
            worst = max(worst, marks + _tail(cells, (n + 1, top), (x, y0 - 2), digit))
    return grid + table + worst + n.bit_length()
