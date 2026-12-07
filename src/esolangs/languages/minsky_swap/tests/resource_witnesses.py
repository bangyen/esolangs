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
    # n=5 hunt best 163; n=6 best 263 (pair 263, diagram 264, p=22),
    # found by annealing on shipped size — the earlier "262 from four
    # converging climb restarts" was a local optimum, not the max.
    # n=7 best 436 (pair 436, diagram 437, p=49), found by annealing
    # on shipped size; the n=7 max is PROVED 436 (see the "Diagram at
    # n=7" section in docs/proofs/minsky-swap-resources.md).
    _maxima = {
        1: "10",
        2: "0110",
        3: "01011001",
        4: "0101011010101001",
        5: "00100111100101101110010001011010",
        6: "1011101010100010101000010110111010011010101010000111101010101010",
        7: (
            "1010101101101010101010001010010110001010101010010010101010101010"
            "1010111010011010101001111110101010100110101010101010001010101010"
        ),
    }
    if n in _maxima:
        tables += (_maxima[n],)
    # Execution + workspace maxima: the n=6 table attains 105 steps and
    # 16 bits; the n=8 table attains 309 steps and 20 bits (both formulas'
    # base terms, with K and W below them).
    _ex_ws = {
        6: "1000011011101111011101011101001101101100111001111100110010111101",
        8: "1101101000100101011110110010000010111101110001100000010011000111101000000000111011101100010101110000010111011011011000111111011100100010111111010110011000001110101111010011100011111010100001101101110111011010010001001001101000011101111001011011100110111101",
    }
    if n in _ex_ws:
        tables += (_ex_ws[n],)
    return tables
