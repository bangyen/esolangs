"""SendStuff's comparisons: one remainder of the number the inputs spell.

``InputNumber`` reads the bits as one decimal number ``V``.  For halves a and
b of k digits it is ``a*10^k + b``, so modulo ``10^k + 1`` it is ``b - a``;
decimal numbers of 0s and 1s sort as the rows do, so ``a < b`` is a range of
remainders.  Modulo 9 it is the count of ones.

Modulo 99 it is ``10 a + b``, for a and b ones at the odd and even places.
Times 11 that is ``110 a + 11 b``, so modulo ``10 m`` its tens are the count
``11 a + b`` modulo m, plus b units below a ten: parity at m = 2, V modulo 3 at 3.

Where the remainders of the rows that answer 1 form one circular range, a
shift before the remainder brings it to the back, where ``DivideBy D`` sends
``x // D``: 1 on ``D <= x < 2D``, 0 below.
"""


def _values(digits: int) -> list[int]:
    """Return the decimal number each row of ``digits`` inputs spells."""
    values = [0]
    for place in range(digits):
        values += [value + 10**place for value in values]
    return values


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


def _test(
    n: int, used: list[int], steps: list[str], found: tuple[int, int, int, int], m: int
) -> str | None:
    """Return the program that tests a range modulo ``m`` after ``steps``, or None."""
    before, first, last, after = found
    if not before < first <= last < after:
        return None
    # The least shift that brings the range to the back.
    shift = max(m - after, 0 if last < m else -m)
    divisor = max(before + shift + 1, (last + shift) // 2 + 1)
    if divisor > first + shift:
        return None
    shift %= m
    low = n - 1 - used[-1]
    body = ["InputNumber"]
    body += [f"DivideBy {10**low}"] if low else []
    body += [f"ModuloBy {10 ** len(used)}"] if used[0] else []
    body += [*steps, *([f"Add {shift}"] if shift else [])]
    body += [f"ModuloBy {m}", f"DivideBy {divisor}", "Add 48", "Output"]
    return "".join(f">({step}" for step in body) + ")" * len(body)


def _together(used: list[int]) -> bool:
    """Say whether ``used`` is a run of inputs; one alone stays a chain of reads."""
    return 1 < len(used) == used[-1] - used[0] + 1


def remainder_test(table: str, n: int, used: list[int]) -> str | None:
    """Test the count of ones or the halves' difference, or None.

    ``table`` is read at the inputs ``used`` of ``n``, which have to lie together.
    """
    if not _together(used):
        return None
    values = _values(len(used))
    moduli = [9] if len(used) % 2 else [9, 10 ** (len(used) // 2) + 1]
    programs = [
        _test(n, used, [], _range([value % m for value in values], table, m), m)
        for m in moduli
    ]
    return min(filter(None, programs), key=len, default=None)


def count_test(table: str, n: int, used: list[int]) -> str | None:
    """Test a count of ones modulo the least period that tells the rows apart."""
    if not _together(used):
        return None
    sums = [value % 99 * 11 for value in _values(len(used))]
    for m in range(20, 101, 10):
        found = _range([total % m for total in sums], table, m)
        if program := _test(n, used, ["ModuloBy 99", "Multiply 11"], found, m):
            return program
    return None
