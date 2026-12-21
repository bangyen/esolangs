"""B-tapemark's cells, steps and written bits, from the layouts' boxes and one walk."""

from functools import cache

from esolangs.languages.b_tapemark.in_place import Shape, draw, shapes

_STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))
_MIRROR = {"\\": (1, 0, 3, 2), "/": (3, 2, 1, 0)}


def _weights(n: int) -> tuple[int, ...]:
    return tuple(1 << (n - 1 - i) for i in range(n))


def _area(shape: Shape) -> int:
    return shape.width * shape.height


def _cells(n: int, _: str) -> int:
    """Unary counted area, then the least box with every chain at its longest.

    A column holds at most one ``N`` a row, and a chain only adds rows.  A
    table folded twice only undercuts this, and not where eleven letters fill
    a column each.
    """
    if n == 1:
        return 9 * 14
    longest = [tuple((1 << a,) for a in range(n))] if n >= 4 else []
    return min(map(_area, shapes(_weights(n), *longest)))


@cache
def _shippable(n: int) -> tuple[Shape, ...]:
    """Every box, at any chain, that the worst case's does not beat.

    For ``n < 10``, where no table folds twice.
    """
    weights, most = _weights(n), _cells(n, "")
    found = set(shapes(weights))
    for chain in range(1 + (1 << (n - 3)) if n >= 4 else 0):
        chains = tuple((min(chain, 1 << a),) for a in range(n))
        found.update(shapes(weights, chains))
    return tuple(shape for shape in found if _area(shape) <= most)


def _bits(v: int) -> int:
    """Bits the snapshot counts for an int: its length (1 for 0), 1 more if negative."""
    return (v.bit_length() or 1) + (v < 0)


def _mark(x: int, y: int) -> int:
    """A cell of either grid: its character and its two coordinates."""
    return 8 + _bits(x) + _bits(y)


def _walk(source: str, bits: str) -> tuple[int, int]:
    """Return the commands and the peak written bits of one row.

    ``|`` steps the other grid's marker, ``*`` copies the cell it skips onto
    a blank one, ``-`` reads into one, ``?`` and ``%`` swap grids on a blank
    and on a mark, a digit or letter heading vertically on its equal, and
    ``!`` halts.
    """
    grids: list[dict[tuple[int, int], str]] = [{}, {}]
    start, heading = (0, 0), 0
    for y, line in enumerate(source.split("\n")):
        for x, char in enumerate(line):
            if char in "><v":
                start, heading = (x, y), {">": 0, "v": 1, "<": 2}[char]
            elif char != " ":
                grids[0][x, y] = char
    charge = sum(_mark(*point) for point in grids[0])
    where = [start, start]
    pending = list(reversed(bits))
    swapped = steps = written = peak = 0
    while True:
        steps += 1
        cmd = grids[swapped].get(where[swapped], " ")
        if cmd == "!":
            return steps, charge + peak + len(bits).bit_length()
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
        elif (
            (cmd == "%" and under != " ")
            or (cmd == "?" and under == " ")
            or (cmd.isalnum() and heading % 2 == 1 and under == cmd)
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


@cache
def _worst(n: int) -> tuple[int, int]:
    """Most commands and most bits over the shippable boxes.

    A 0 writes more and walks further than a 1, so row 0 is longest, from an
    ``N`` cell where there is a chain.  A column input's 1 leaves the pointer
    further west, where a mark's column takes more bits.
    """
    steps = bits = 0
    for shape in _shippable(n):
        rows = 1 << shape.row_bits
        size = 1 << (n - shape.folds)
        cells = ("N" if any(shape.chains) else "0") + "0" * (size - 1)
        source = draw(_weights(n), cells, shape)
        columns = size // rows
        for first in {0, size % (1 << n)}:
            for row in (0, columns - 1):
                walked, written = _walk(source, f"{first + row:0{n}b}")
                steps, bits = max(steps, walked), max(bits, written)
    return steps, bits


def _steps(n: int, _: str) -> int:
    """E: a symmetric table's counted layout, 50n + 24, or the longest row."""
    return max(50 * n + 24, _worst(n)[0] if n > 1 else 0)


def _workspace(n: int, _: str) -> int:
    """Peak configuration plus input cursor; see b-tapemark-workspace.md."""
    # Both counted unary tables attain 746 on either row.
    return _worst(n)[1] if n > 1 else 746
