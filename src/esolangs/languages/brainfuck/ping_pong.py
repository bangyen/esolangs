"""brainfuck's packed table, its first inputs read by one counted loop.

The packed program (:func:`~esolangs.languages.brainfuck.generator._packed`)
chains the first seven inputs' digits one by one.  Here one loop reads them,
two a pass, doubling the index from one cell to the other and back; the 48s
the digits carry are cancelled by units added in the loop, the cheapest of a
fixed list of them.  The last digit is taken off the row's cell with a 48 that
then holds the answer: the cell less the bit is -1 or 0 only where it is 0.
"""

from collections.abc import Callable, Sequence
from functools import cache
from itertools import pairwise, product

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.raw_index import add

#: The row's cell less the last bit at the head, a 48 two right: that 48 is
#: made a 49 unless the cell is -1 or 0, and printed.
_DECODE = "[+[[-]>>+<<]]>>."
#: Units tried at each of the three places in the chain.
_UNITS = range(-8, 9)


def _units(count: int) -> str:
    """Return ``count`` units up, or down if it is negative."""
    return ("+" if count > 0 else "-") * abs(count)


@cache
def _offsets(m: int) -> tuple[int, int, int, str]:
    """Return the units after the first reads, after each pass's two, and last.

    Together they take the m digits' 48s off the index, ``48 * (2**m - 1)``
    modulo 256; the cheapest of the fixed candidates is kept.
    """
    odd, passes = (m - 1) % 2, (m - 1) // 2
    # A unit added after input i (from 0) is doubled once a later input.
    first = 1 << (m - 1 - odd)
    second = sum(1 << (m - 2 - odd - 2 * j) for j in range(passes))
    third = sum(1 << (m - 3 - odd - 2 * j) for j in range(passes))
    need = _ASCII_ZERO * ((1 << m) - 1) % 256
    best: tuple[int, int, int, int, str] | None = None
    for p, b, a in product(_UNITS, _UNITS, _UNITS):
        last = add((-need - p * first - b * second - a * third) % 256)
        cost = abs(p) + abs(b) + abs(a) + len(last)
        if best is None or cost < best[0]:
            best = (cost, p, b, a, last)
    assert best is not None
    return best[1:]


def loop_chain(m: int) -> str:
    """Read m inputs into the index at the head, the two cells right of it zero.

    An even count is read whole by the loop, two inputs a pass; an odd one
    reads two first, the second doubled onto the first.
    """
    odd, passes = (m - 1) % 2, (m - 1) // 2
    p, b, a, last = _offsets(m)
    code = (">,<,>[-<++>]<" if odd else ",") + _units(p)
    if passes:
        code += f">>{'+' * passes}[-<,{_units(b)}<[->++<],{_units(a)}>[-<++>]>]<<"
    return code + last


def ping_pong(
    cells: Sequence[str],
    used: Sequence[int],
    n: int,
    move: Callable[[int], str],
    chained: int,
) -> str | None:
    """Write the packed program, its first inputs read by :func:`loop_chain`.

    ``cells`` hold the rows two a cell, ``move`` counts strides and ``chained``
    inputs at most are read at once, as the packed program does.  ``None`` where
    an ignored input falls among the first ones.
    """
    *gaps, last, trailing = [b - a - 1 for a, b in pairwise([-1, *used, n])]
    first, later = gaps[:chained], gaps[chained:]
    if any(first):
        return None
    code = ">".join(reversed(cells)) + ">"
    code += loop_chain(len(first)) + move(1 << len(later))
    while later:
        summed, later = later[:chained], later[chained:]
        code += ">"
        for at, gap in enumerate(summed, 1):
            code += "," * (gap + 1) + f"[-<{'+' * (1 << (len(summed) - at))}>]"
        code += "<" + add(-_ASCII_ZERO * ((1 << len(summed)) - 1))
        code += move(1 << len(later))
    code += "," * last + ",[-<->]" + ("," * trailing + "[-]") * (trailing > 0)
    return code + add(_ASCII_ZERO) + "[-<+>>+<]<" + _DECODE
