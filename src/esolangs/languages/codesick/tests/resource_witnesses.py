"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witness_builders import _codesick_chars_worst
from tests.proofs._witnesses import _codesick_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    witnesses = (_codesick_worst(n), _codesick_chars_worst(n))
    if n <= 3:
        return (
            *witnesses,
            "".join(str((row ^ (row >> (n - 1))) & 1) for row in range(1 << n)),
        )
    if n == 4:
        return (
            *witnesses,
            "".join(
                str(int(a ^ (d if b else c)))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return witnesses
