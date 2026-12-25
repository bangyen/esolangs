"""Number constants and short names for the Collatz Multiverse generators."""

import re
from collections import Counter
from collections.abc import Iterable
from itertools import chain, count, product
from string import ascii_letters, digits


def _cm_plan(m: int) -> tuple[int, int]:
    """Return ``(b, c)`` with ``m = 2 b + c``, ``b`` odd and ``0 <= c <= 3``.

    ``v = a x + b`` applies the Collatz rule to ``v``: odd or zero becomes
    ``v * a + b``, even halves.  A fresh register copies ``b`` with
    ``v = z x + b``; ``b`` odd then makes ``b * k2 + c``.  Since
    ``2 b`` is 2 mod 4, ``c = (m - 2) mod 4`` forces ``b`` odd, so a constant
    needs its halving chain plus k3: O(log m) lines, within ~2 lines of the
    minimal exhaustive plan (test oracle).  Needs ``m >= 3``.
    """
    c = (m - 2) % 4
    return (m - c) // 2, c


def _cm_chain(need: Iterable[int]) -> dict[int, tuple[int, int]]:
    """Map the constants above 2 to their odd-halving ``(b, c)`` plan."""
    plan: dict[int, tuple[int, int]] = {}
    todo = [n for n in need if n > 2]
    while todo:
        m = todo.pop()
        if m not in plan:
            plan[m] = _cm_plan(m)
            todo += [v for v in plan[m] if v > 2]
    return plan


def _cm_constants(needed: Iterable[int]) -> list[str]:
    """Lines building the constants ``needed`` from line 1, k1 and k2 captured."""
    lines = ["k1=z x+lineNumber,NOT PRINT.", "k2=z x+lineNumber,NOT PRINT."]
    for n, (b, c) in sorted(_cm_chain(needed).items()):
        lines.append(f"k{n}=z x+k{b},NOT PRINT.")
        addend = f"k{c}" if c else "zero"
        lines.append(f"k{n}=k2 x+{addend},NOT PRINT.")
    return lines


#: The shortest assignment that does nothing: ``z`` is the zero register.
_PAD = "z=z x+z"
#: Arrays, constants, repeated cells and input registers.
RENAMED = r"\b[akuw]\d+\b"


def named(program: str, taken: frozenset[str]) -> str:
    """Give the most used constants and registers the shortest names left."""
    counts = Counter(re.findall(RENAMED, program))
    letters = ascii_letters + "_"
    first = [name for name in letters if name not in taken]
    spare = chain(
        first,
        (
            "".join(name)
            for size in count(1)
            for name in product(first, *[letters + digits] * size)
        ),
    )
    names = dict(zip((name for name, _ in counts.most_common()), spare, strict=False))
    return re.sub(RENAMED, lambda match: names[match.group()], program)
