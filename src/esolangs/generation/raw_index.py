"""Brainfuck text adding constants and summing raw digit bytes into an index."""

from collections.abc import Iterator
from functools import cache
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO


def signed(amount: int) -> int:
    """Return ``amount`` modulo 256, nearest zero."""
    return (amount + 128) % 256 - 128


def add_forms(amount: int, gap: int = 1) -> list[str]:
    """Every way :func:`add` writes ``amount``: units, or a loop and units."""
    amount = signed(amount)
    size, sign = abs(amount), "+" if amount > 0 else "-"
    right, left = ">" * gap, "<" * gap
    forms = [sign * size]
    for passes in range(2, size):
        step, rest = divmod(size + passes // 2, passes)
        rest -= passes // 2
        units = sign * rest if rest > 0 else "+-"[sign == "+"] * -rest
        forms.append(f"{right}{'+' * passes}[{left}{sign * step}{right}-]{left}{units}")
    return forms


@cache
def add(amount: int, gap: int = 1) -> str:
    """Add to the cell, through the zero cell ``gap`` right of it if shorter.

    A loop adds a multiple, and units outside it the rest.
    """
    return min(add_forms(amount, gap), key=len)


#: Print the bit under the head, the cell right of it zero.
PRINT = add(_ASCII_ZERO) + "."


def read(gap: int = 1) -> str:
    """Read a digit and reduce it to its bit, using the zero cell ``gap`` right."""
    return "," + add(-_ASCII_ZERO, gap)


def raw_bias(width: int, skip: int, *, flip: bool = False) -> tuple[str, str]:
    """Return what to add before and after doubling in ``width`` raw digits.

    Their bytes exceed the index by 48(2^width - 1); ``skip`` comes off too.
    ``flip`` is for digits taken off, indexing from the last place down.
    """
    step = 1 << width
    total = (_ASCII_ZERO + 1 if flip else -_ASCII_ZERO) * (step - 1) - skip
    return min(
        (
            (add(before), add(total - before * step))
            for before in range(-(128 // step) - 1, 128 // step + 2)
        ),
        key=lambda parts: len(parts[0] + parts[1]),
    )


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
    units = (-1, 1) if total & 1 else (0,)
    return min(
        (
            [*_places((total - unit) >> 1, width - 1, period // 2), add(unit)]
            for unit in units
        ),
        key=lambda parts: sum(map(len, parts)),
    )


def sum_inputs(places: list[int], *, double: bool, flip: bool = False) -> str:
    """Add raw inputs to the cell, or take them off, doubling it before each or not.

    The two cells right of it start at zero.  Ignored inputs up to the
    last place are read too, and the right cell of the two ends at zero.
    """
    fold, twice = ("[-<->]", "<[->--<]>") if flip else ("[-<+>]", "<[->++<]>")
    loop = f"[-<,{twice + fold if double else fold}>]"
    code, at = ">>", 0
    for first, last in runs(places):
        if first > at:
            code += f"<{',' * (first - at)}>"
        code += "+" * (last - first + 1) + loop
        at = last + 1
    return code + "<<"


def runs(places: list[int]) -> list[tuple[int, int]]:
    """Return the first and last of each run of adjacent inputs."""
    cuts = [i for i, (a, b) in enumerate(pairwise(places), 1) if b - a > 1]
    return [(places[a], places[b - 1]) for a, b in pairwise([0, *cuts, len(places)])]


def filled_gaps(essential: list[int]) -> Iterator[list[int]]:
    """Yield the inputs to index: the essential ones, then with gaps filled.

    Each gap costs a loop of its own, and filling it doubles the table an
    ignored input; the shortest go first.
    """
    places = set(essential)
    yield essential
    gaps = [(b - a, a) for a, b in pairwise(essential) if b - a > 1]
    for length, at in sorted(gaps):
        places.update(range(at, at + length))
        yield sorted(places)
