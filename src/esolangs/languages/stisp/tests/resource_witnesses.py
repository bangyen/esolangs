"""Named witnesses for the generated resource bounds."""

from itertools import product
from random import Random

from tests.proofs._witness_builders import _diagram_witness
from tests.proofs._witnesses import _unequal_first


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        *((_unequal_first(n),) if n >= 2 else ()),
        *_diagram_witness("stisp", n, 7, "workspace_witness", bottom=1),
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    other = _other_witnesses(n)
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
