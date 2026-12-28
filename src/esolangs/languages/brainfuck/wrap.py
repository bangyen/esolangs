"""brainfuck text adding constants, some by a loop its helper wraps past 0.

Memory wraps on overflow and underflow (the page), so a helper cell started at
``s`` and stepped ``d`` a pass reaches 0 after a fixed count ``t`` of passes, and
the loop adds ``e`` a pass, ``e * t`` in all: ``>-[<+>-----]<---`` writes 48.
:func:`add` races that form against the shared unit and counted-loop forms.
"""

from collections.abc import Sequence
from functools import cache
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.raw_index import add as counted_add
from esolangs.generation.raw_index import signed

#: Units tried for a wrap loop's start, step and amount a pass.
_UNITS = range(-12, 13)


def units(count: int) -> str:
    """Return ``count`` units up, or down if it is negative."""
    return ("+" if count > 0 else "-") * abs(count)


@cache
def wraps(start: int, step: int) -> int | None:
    """Passes until a cell started at ``start`` and stepped ``step`` reads 0."""
    for passes in range(1, 257):
        if (start + step * passes) % 256 == 0:
            return passes
    return None


@cache
def wrap_form(amount: int, gap: int = 1) -> str:
    """Add ``amount`` by a loop on the zero cell ``gap`` right, run until it wraps.

    The fewest units over the fixed start, step and amount lists, the rest
    added outside the loop.
    """
    best: tuple[int, int, int, int, int] | None = None
    for start in _UNITS:
        for step in _UNITS:
            if not start or not step or (passes := wraps(start, step)) is None:
                continue
            for each in _UNITS:
                if each:
                    rest = signed(amount - each * passes)
                    cost = abs(start) + abs(step) + abs(each) + abs(rest)
                    if best is None or cost < best[0]:
                        best = (cost, start, step, each, rest)
    assert best is not None  # start 1, step -1 wraps in one pass
    _, start, step, each, rest = best
    right, left = ">" * gap, "<" * gap
    looped = f"[{left}{units(each)}{right}{units(step)}]"
    return f"{right}{units(start)}{looped}{left}{units(rest)}"


def add(amount: int, gap: int = 1) -> str:
    """Add to the cell, through the zero cell ``gap`` right of it if shorter.

    Not cached: :func:`wrap_form` is looked up at each call, so switching it
    off (tests/plain.py) leaves the shared forms.
    """
    counted, wrapped = counted_add(amount, gap), wrap_form(amount, gap)
    return wrapped if len(wrapped) < len(counted) else counted


def print_bit() -> str:
    """Print the bit under the head, the cell right of it zero."""
    return add(_ASCII_ZERO) + "."


def place_lookup(table: str, used: Sequence[int], n: int) -> str:
    """Lay a row a cell, the last first; an input moves the head by its place.

    ``table`` is over the ``used`` of ``n`` inputs, and a zero cell is right of
    each row's.
    """
    code = ">>".join("+" * int(row) for row in reversed(table)) + ">"
    *gaps, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    for at, gap in enumerate(gaps):
        code += (
            "," * gap + "," + add(-_ASCII_ZERO, 2) + f"[-{'<' * (len(table) >> at)}]"
        )
    return code + ("," * trailing + "[-]") * (trailing > 0) + "<" + print_bit()


def chain_inputs(gaps: list[int], extra: int = 0) -> str:
    """Read digits raw and fold each into the next, doubled, in flat loops.

    ``gaps`` ignored inputs precede each.  The index plus ``extra`` ends one
    cell right an input after the first, modulo 256, cells behind it zero.
    """
    total = extra - _ASCII_ZERO * ((1 << len(gaps)) - 1)
    first, *others = _places(total, len(gaps), 256)
    code = "," * (gaps[0] + 1) + first
    for gap, fix in zip(gaps[1:], others, strict=True):
        code += ">" + "," * (gap + 1) + "<[->++<]>" + fix
    return code


def _places(total: int, width: int, period: int) -> list[str]:
    """Spell ``total`` modulo ``period`` in doubling places, the highest first.

    Only the highest takes more than one unit.
    """
    if width == 1:
        return [add((total + period // 2) % period - period // 2)]
    choices = (-1, 1) if total & 1 else (0,)
    return min(
        (
            [*_places((total - unit) >> 1, width - 1, period // 2), add(unit)]
            for unit in choices
        ),
        key=lambda parts: sum(map(len, parts)),
    )
