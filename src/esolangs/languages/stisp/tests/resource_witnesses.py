"""Named witnesses for the generated resource bounds."""

from itertools import product
from random import Random

from tests.proofs._witnesses import _unequal_first


def workspace_witness(n: int) -> str:
    """Select AND or its complement on the suffix, giving the root 2n atoms."""
    prefix = (1 << (n - 1)) - 1
    return "0" * prefix + "1" + "1" * prefix + "0"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    other = (workspace_witness(n),) + ((_unequal_first(n),) if n >= 2 else ())
    if n == 3:
        table = "".join(
            str(int(d ^ (a and b))) for a, b, d in product((False, True), repeat=3)
        )
        return (
            *other,
            table,
        )
    if n == 4:
        table = "".join(
            str(int(d ^ a ^ ((a ^ b) and c)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (
            *other,
            table,
        )
    if n == 5:
        return (*other, "11101001111001100101101001101001")
    if 6 <= n <= 8:
        seed = 568 if n == 7 else 766
        return (*other, format(Random(seed).getrandbits(1 << n), f"0{1 << n}b"))
    return other
