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
    if n == 8:
        # The race's cap, 759: 98 pairs of 10, every level as wide as they allow.
        widest = "DAAA8A2AAAA1EAAAA8EB7AA9A5AEABA0BA9ACAAAAAA2AAAAA6AAA3AAAA6A4AAA"
        tables += (f"{int(widest, 16):0256b}",)
    if n in _maxima:
        tables += (_maxima[n],)
    # Execution + workspace maxima: the n=5 table attains 67 steps and 15 bits,
    # found by climbing on the diagram's length less the pair route's, at most 1
    # in 160 climbs.  The n=6 table attains 105 steps and
    # 16 bits; the n=8 table attains 309 steps and 20 bits (both formulas'
    # base terms, with K and W below them).
    _ex_ws = {
        5: "11101001010101101101010001110101",
        6: "1000011011101111011101011101001101101100111001111100110010111101",
        8: (
            "110110100010010101111011001000001011110111000110000001001100011110100000"
            "000011101110110001010111000001011101101101100011111101110010001011111101"
            "011001100000111010111101001110001111101010000110110111011101101001000100"
            "1001101000011101111001011011100110111101"
        ),
    }
    if n in _ex_ws:
        tables += (_ex_ws[n],)
    # Exhaustive execution and workspace maxima at n=1..4.
    _small = {
        1: ("01",),
        2: ("1001", "0100"),
        3: ("00100001", "00000001"),
        4: ("0001011001101001", "0000000100100011"),
    }
    tables += _small.get(n, ())
    return tables
