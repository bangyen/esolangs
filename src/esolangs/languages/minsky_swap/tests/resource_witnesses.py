"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _diagram_witness
from tests.support.witness_tables import second_last_zero


def _named_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        *_diagram_witness("minsky_swap", n, bottom=1),
        *_diagram_witness("minsky_swap", n, 5, "source_witness", bottom=1),
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    tables: tuple[str, ...] = ()
    tables += (second_last_zero(n),)
    tables += _named_witnesses(n)
    if n >= 2:
        tables += ("10" * ((1 << (n - 1)) - 1) + "11",)
    # Scaling maxima: n=1..4 proved by exhaustion (25, 38, 57, 92);
    # n=5, 6 hunt bests (163, 262) from four converging climb restarts.
    _maxima = {
        1: "10",
        2: "0110",
        3: "01011001",
        4: "0101011010101001",
        5: "00100111100101101110010001011010",
        6: "1011001110100110000110011010101010101110001010101010100010100010",
    }
    if n in _maxima:
        tables += (_maxima[n],)
    return tables
