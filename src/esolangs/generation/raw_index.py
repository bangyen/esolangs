"""Brainfuck text adding constants and summing raw digit bytes into an index."""

from functools import cache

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
