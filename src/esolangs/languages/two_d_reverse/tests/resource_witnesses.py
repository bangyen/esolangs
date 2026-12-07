"""The widest stored row, longest index detour and four-command output exit."""

import random

from esolangs.languages.two_d_reverse.proof_formulas import geometry

# n=4: a table whose lookup reaches the scaling formula (189 characters),
# found by exhaustive search over all 65536 four-input tables. It is not
# a full-row table, so the docstring's "bounds there" still holds for those.
_WIDE_N4 = "1101100111111111"


def resource_tables(n: int) -> tuple[str, ...]:
    """A full first memory row over seeded bits.

    The lookup's size, steps and workspace depend only on that row once
    every input is read.  Random rows keep the diagram wider than the lookup
    from n = 5 to 13 (seed 1 loses at 5); below 5 the diagram wins on every
    full-row table, so the lookup maxima are bounds there, not reached.
    """
    columns = geometry(n, "")["A"]
    rng = random.Random(2)
    rest = (1 << n) - columns
    tables = ("1" * columns + "".join(rng.choice("01") for _ in range(rest)),)
    if n == 4:
        tables += (_WIDE_N4,)
    return tables
