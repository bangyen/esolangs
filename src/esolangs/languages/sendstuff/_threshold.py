"""SendStuff's comparisons: one remainder of the number the inputs spell.

``InputNumber`` reads the bits as one decimal number ``V``.  For halves a and
b of k digits it is ``a*10^k + b``, so modulo ``10^k + 1`` it is ``b - a``, and
modulo ``10^k - 1`` it is ``a + b``, no digit of which carries.  Decimal
numbers of 0s and 1s sort as the rows do, so ``a < b`` is a range of
remainders.  So is the carry of ``a + b``: it needs a digit 2 after leading
1s, a sum of at least ``11...12``.  ``V`` itself sorts the rows, and modulo 9
it is their count of ones.

Where the remainders of the rows that answer 1 form one circular range, a
shift before the remainder brings it to either end.  At the front ``Divide D``
sends ``D // x``: 1 on ``D/2 < x <= D``, 0 above.  At the back ``DivideBy D``
sends ``x // D``: 1 on ``D <= x < 2D``, 0 below.
"""

from collections.abc import Iterator

from esolangs.generation.projection import essential_inputs, read_at


def _values(digits: int) -> list[int]:
    """Return the decimal number each row of ``digits`` inputs spells."""
    values = [0]
    for place in range(digits):
        values += [value + 10**place for value in values]
    return values


def _moduli(digits: int) -> Iterator[int]:
    """Yield the moduli in order: count, the halves' sum and difference, row."""
    yield 9
    if digits % 2 == 0:
        yield 10 ** (digits // 2) - 1
        yield 10 ** (digits // 2) + 1
    yield 10**digits


def _range(residues: list[int], table: str, modulus: int) -> tuple[int, int, int, int]:
    """Return the 0 before a circular range of 1s, its ends, and the 0 after.

    All are unreduced and ascending, the first 1 in ``[0, modulus)``.  Without
    such a range the two 0s are not outside its ends.
    """
    zeros = [r for r, bit in zip(residues, table, strict=True) if bit == "0"]
    ones = [r for r, bit in zip(residues, table, strict=True) if bit == "1"]
    first, last = min(ones), max(ones)
    if min(zeros) < first or max(zeros) > last:
        # Not wrapped: a 0 between the ends is caught by the caller's check.
        before = max((r for r in zeros if r <= last), default=max(zeros) - modulus)
        after = min((r for r in zeros if r >= first), default=min(zeros) + modulus)
        return before, first, last, after
    # Every 0 lies between two 1s, so the range wraps past the modulus.
    low, high = min(zeros), max(zeros)
    first = min((r for r in ones if r >= low), default=modulus)
    last = max((r for r in ones if r <= high), default=-1) + modulus
    return high, first, last, low + modulus


def _front(
    before: int, first: int, last: int, modulus: int
) -> Iterator[tuple[int, list[str]]]:
    """Yield shifts that bring the range to the front, and the test after them."""
    width = last - first + 1
    # A range at least as far from 0 as it is wide needs no second shift.
    for start in {0, min(width, first - before - 1), first}:
        if start < first - before:
            end = start + width - 1
            lift = max(0, end - 2 * start + 1)
            test = [f"Add {lift}"] if lift else []
            yield (start - first) % modulus, [*test, f"Divide {end + lift}"]


def _back(
    before: int, first: int, last: int, after: int, modulus: int
) -> Iterator[tuple[int, list[str]]]:
    """Yield the least shift that brings the range to the back, and its test."""
    shift = max(modulus - after, 0 if last < modulus else -modulus)
    divisor = max(before + shift + 1, (last + shift) // 2 + 1)
    if divisor <= first + shift:
        yield shift % modulus, [f"DivideBy {divisor}"]


def threshold(table: str, n: int) -> str | None:
    """Return the shortest program that tests one remainder, or None."""
    used = essential_inputs(table, n)
    # One input stays a chain of reads.
    if len(used) < 2 or used[-1] - used[0] + 1 != len(used):
        return None
    inner = read_at(table, used, n)
    values = _values(len(used))
    row = 10 ** len(used)
    low = n - 1 - used[-1]
    bodies = []
    for modulus in _moduli(len(used)):
        found = _range([value % modulus for value in values], inner, modulus)
        before, first, last, after = found
        if not before < first <= last < after:
            continue
        strip = [f"DivideBy {10**low}"] if low else []
        if used[0] and modulus != row:
            strip.append(f"ModuloBy {row}")
        for shift, test in (
            *_front(before, first, last, modulus),
            *_back(*found, modulus),
        ):
            steps = [f"Add {shift}"] if shift else []
            if shift or used[0] or modulus != row:
                steps.append(f"ModuloBy {modulus}")
            bodies.append(["InputNumber", *strip, *steps, *test, "Add 48", "Output"])
    programs = [
        "".join(f">({step}" for step in body) + ")" * len(body) for body in bodies
    ]
    return min(programs, key=len, default=None)
