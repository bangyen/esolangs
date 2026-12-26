"""Super SNUSP Boolean program generator: a packed-integer lookup.

Each input adds its weight to cell 0, which starts at the least sum's negative;
cell 1 holds the table as one decimal literal (a digit run is
``cell * 10 + digit``), shifts it by the sum and takes the low bit.  An ignored
input is read into scratch.  The weights are the row's places, or signed ones
whose sum tells the answers apart: ``a < b`` at n=12 takes 1,393 -> 185 chars
(2026-12-26).
The random ``=`` opcode is never used.

A table few states answer takes one step in a three-row loop (:mod:`.walk`), on
area.

Size:
    The table's decimal digits, at most ceil(0.30103(T-1)), and O(n log T) chars.
    n=2 parity: 32 chars, n=8 parity: 47 chars, n=16 parity: 49 chars.

Decisions:
    A packed integer has no subtrees to share.  The balanced layout writes the
    literal as Horner chunks (:func:`_chunked`), since a fold cannot split a digit
    run and one run ~0.3T wide made the balanced area T**2.
"""

import re
from collections.abc import Sequence
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import input_weights, readings, signed_sums
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.super_snusp.walk import area, walked
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

__all__ = ["super_snusp"]


def _chunked(value: int, digits: int) -> str:
    """Leave ``value`` in cell 1 from cell 0, in literals of at most ``digits``.

    Cell 2 stages each chunk's bit count and value on the stack.
    """
    # The largest bit count whose chunk, 2**bits - 1, fits the digits.
    bits = (10**digits).bit_length() - 1
    count = max(1, -(-value.bit_length() // bits))
    first, *chunks = (
        format_integer(value >> bits * at & (1 << bits) - 1)
        for at in reversed(range(count))
    )
    if not chunks:
        return f">{first}"
    steps = ">".join(f"<[>{chunk}{{<+$" for chunk in chunks)
    return f">{first}>{bits}{{{steps}$"


def _places(weights: Sequence[int]) -> bool:
    """Whether the inputs with a weight have the row's own."""
    used = [weight for weight in weights if weight]
    return used == [1 << at for at in reversed(range(len(used)))]


def _line(weights: Sequence[int], low: int, table: str, digits: int = 0) -> str:
    """Print the entry at the sum less ``low``; 48 and 2 wait on the stack."""
    parts = [str(-low)]
    places = _places(weights)
    for weight in weights:
        if weight and places:
            # The 2 on the stack doubles the row.
            parts.append("*>,%{<+$")
        elif weight:
            scaled = f"{abs(weight)}*${{" if abs(weight) > 1 else ""
            parts.append(f">,%{{{scaled}<{'-' if weight < 0 else '+'}$")
        else:
            parts.append(">,<")
    value = int(table[::-1], 2)
    literal = _chunked(value, digits) if digits else f">{format_integer(value)}"
    return f'"48{{2{{{"".join(parts)}{literal}<{{>]$%$+.'


def _constant(table: str, n: int) -> str | None:
    """Read every input and print the one answer, if there is one."""
    return None if len(set(table)) > 1 else f'"{"," * n}4{8 + int(table[0])}.'


def _lookup(table: str, n: int) -> tuple[Sequence[int], int, str]:
    """Return the weights, least sum and answers of the shortest line."""
    lookups: list[tuple[Sequence[int], int, str]] = []
    for used in readings(table, n):
        row = input_weights(table, n, essential=used)
        lookups += (row.weights, 0, row.table), *signed_sums(row)
    return min(lookups, key=lambda lookup: len(_line(*lookup)))


def _tokens(program: str) -> list[str]:
    """Split ``program`` into the pieces a fold may not break apart.

    Every command is one cell except a run of digits: a digit multiplies
    what the cell already holds by ten, and *any* non-digit clears that, so
    the mirrors of a fold between ``4`` and ``8`` would leave 4 and 8
    instead of 48.
    """
    return re.findall(r"\d+|.", program, re.DOTALL)


def _folded(tokens: list[str], limit: int) -> str:
    r"""Fold ``program`` into a boustrophedon inside ``width`` columns.

    ``\\`` then ``/`` stacked turn an eastward row round in one row and one
    column; at the west edge ``/`` then ``\\`` turn it back.  A westward row
    is written in the order the pointer meets its cells (right to left on the
    page).  Mirrors sit at the far edges with a blank gap before them, which
    the pointer walks over, so no padding commands are needed. The limit
    is at least two more than the longest token.
    """
    cells: dict[tuple[int, int], str] = {}
    row, col, step = 0, 0, 1
    index = 0
    # One row per iteration; the last breaks out before placing mirrors.
    while True:
        edge = limit - 1 if step == 1 else 0
        mirror, under = ("\\", "/") if step == 1 else ("/", "\\")
        room = abs(edge - col)
        taken: list[str] = []
        used = 0
        while index < len(tokens):
            token = tokens[index]
            if taken and used + len(token) > room:
                break
            taken.append(token)
            used += len(token)
            index += 1
        for i, char in enumerate("".join(taken)):
            cells[row, col + i * step] = char
        if index == len(tokens):
            break
        cells[row, edge] = mirror
        cells[row + 1, edge] = under
        row += 1
        step = -step
        col = edge + step
    height = max(r for r, _ in cells) + 1
    ends: dict[int, int] = {}
    for r, c in cells:
        ends[r] = max(ends.get(r, 0), c)
    return "\n".join(
        "".join(cells.get((r, c), " ") for c in range(ends.get(r, -1) + 1)).rstrip()
        for r in range(height)
    )


def _folds(flat: str, widths: Sequence[int]) -> list[str]:
    """Return ``flat`` at each width: whole, folded, or a column under the floor.

    A digit run cannot be split, so the longest and two mirrors are the floor.
    """
    tokens = _tokens(flat)
    floor = max(map(len, tokens)) + 2
    found = []
    for width in widths:
        if len(flat) <= width:
            found.append(flat)
        elif 0 < width < floor:
            # The wiki permits an unmarked entry, at the bottom right.
            found.append("\n".join(reversed("/" + flat[1:])))
        else:
            found.append(_folded(tokens, max(width, floor)))
    return found


def super_snusp(truth_table: str, width: int | None = None) -> str:
    """Return the smaller of the lookup's line, folded to ``width``, and the walk.

    A width under the longest literal's gives one column, and one under 1 the
    narrowest fold.
    """
    n = _validate_truth_table(truth_table)
    flat = _constant(truth_table, n) or _line(*_lookup(truth_table, n))
    walk = walked(truth_table, n)
    if (
        walk is not None
        and area(walk) < len(flat)
        and (width is None or max(map(len, walk.split("\n"))) <= width)
    ):
        return walk
    return flat if width is None else _folds(flat, [width])[0]


def _balanced(table: str) -> str:
    """Return the squarest layout of the line, its literal whole or in chunks."""
    n = _validate_truth_table(table)
    lookup = _lookup(table, n)
    fixed = _constant(table, n)
    flat = fixed or _line(*lookup)
    side = isqrt(CELL_ASPECT * len(flat) - 1) + 1
    found = [flat]
    for digits in (0, *(max(2, side // part) for part in (2, 4, 8))):
        line = fixed or _line(*lookup, digits)
        side = isqrt(CELL_ASPECT * len(line) - 1) + 1
        # Every row but the last fills its width less three, so the squarest is here.
        near = range(side - 1, side + (4 + CELL_ASPECT) // 2 + 1)
        found += _folds(line, [0, 1, *near])
    if (walk := walked(table, n)) is not None:
        found.append(walk)
    return min(found, key=balance_score)


def super_snusp_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balanced(request.table)
    return super_snusp(request.table, request.width)
