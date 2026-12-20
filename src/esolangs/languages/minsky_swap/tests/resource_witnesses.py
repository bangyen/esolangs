"""Named witnesses for the generated resource bounds."""

import random

from esolangs.languages.minsky_swap.generator import _places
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
    _maxima = {
        1: "10",
        2: "0110",
        3: "01011001",
        4: "0101011010101001",
        5: "00100111100101101110010001011010",
        6: "1011101010100010101000010110111010011010101010000111101010101010",
    }
    if n > 6:
        tables += (_held_witness(n),)
    if n in _maxima:
        tables += (_maxima[n],)
    # Execution + workspace maxima: the n=5 table attains 67 steps and 15 bits,
    # found by climbing on the diagram's length less the pair route's, at most 1
    # in 160 climbs.  The n=6 table attains 105 steps and 16 bits: the base
    # terms, with K and W below them.
    _ex_ws = {
        5: "11101001010101101101010001110101",
        6: "1000011011101111011101011101001101101100111001111100110010111101",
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


def _held_witness(n: int) -> str:
    """Rows of wide targets, but for the last one's top place and longest run."""
    held = 2 if n < 12 else 3
    _, places = _places(1 << held)
    cells = sorted(places, key=places.__getitem__)
    wide = cells[: 13 if held == 2 else 224]
    rows = random.Random(n).choices(wide, k=(1 << (n - held)) - 1)
    return "".join([*rows, cells[-1]])
