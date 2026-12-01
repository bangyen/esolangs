"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witness_builders import _diagram_witness
from tests.proofs._witnesses import _quassaunt_stack, _quassaunt_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        _quassaunt_worst(n),
        *((_quassaunt_stack(n),) if n >= 3 else ()),
        *_diagram_witness("quassaunt", n, 21),
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining Boolean shapes and the existing resource witnesses."""
    other = _other_witnesses(n)
    if n <= 2:
        return (*other, ("01", "0110")[n - 1])
    if n == 3:
        table = "".join(
            str(int((b or not c) if a else b and c))
            for a, b, c in product((False, True), repeat=3)
        )
        return (*other, table)
    if n == 4:
        table = "".join(
            str(int((not c and d if b else c) if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (*other, table)
    return other
