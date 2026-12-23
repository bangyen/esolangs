"""Tables whose interchangeable inputs count by class answer in every read order."""

import random

import pytest

import esolangs
from esolangs.generation.projection import counted_lookup, input_weights
from tests.support.witness_tables import narrow_automaton, row_bits

# ``-`` is ignored.  The last input shares the heavier weight in the first, the
# first read is not the unit weight in either, and once an ``a`` is set the
# third table's ``b`` inputs change nothing.
_ORDERS = {
    "abba-ab": lambda a, b: "0100101101110"[3 * a + b],
    "aabbaabb": lambda a, b: "0001011001101100111010011"[5 * a + b],
    "abbab": lambda a, b: str(b & 1 if a == 0 else a - 1),
}
_LANGUAGES = """
    artppeice; Backstroke; BFStack; Blindfolded Arithmetic; Boolfuck; Clockwise;
    Decleq; !dragon!eater!67!loves!eating!children!; Eval; Hot; Kiss; Line; Markont;
    Minsky Swap; moar cheese :3; Monotonic Boolfuck; Nybbleist; 1-866-025-4037;
    Painfuck; Pilas; ///; SLOW ACV MAMMALIAN; Sonata; Suffolk; Thue; Underload;
    Unlambda; Yayimhere-like esolang II
"""


def _ones(row: str, order: str, name: str) -> int:
    return sum(bit == "1" for bit, c in zip(row, order, strict=True) if c == name)


@pytest.mark.parametrize("language", [x.strip() for x in _LANGUAGES.split(";")])
def test_classes_count_whatever_order_they_are_read_in(language: str) -> None:
    for order, output in _ORDERS.items():
        n = len(order)
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        table = "".join(
            output(*(_ones(row, order, name) for name in "ab")) for row in rows
        )
        artifact = esolangs.generate(language, table)
        for row in {0, (1 << n) - 1, *random.Random(n).sample(range(1 << n), 14)}:
            bits = [int(bit) for bit in rows[row]]
            assert artifact.evaluate(bits).answer == table[row], (order, rows[row])


@pytest.mark.parametrize("language", ["Unlambda", "Yayimhere-like esolang II"])
def test_a_weight_can_be_a_large_part_of_the_table(language: str) -> None:
    """Two alike inputs of fourteen weigh 4,096.

    Unlambda's numeral recursed once a unit; Yayimhere's step abstracted every
    level again.
    """
    table = narrow_automaton(14, 12, 5)
    weighted = counted_lookup(input_weights(table, 14))
    assert weighted is not None
    assert max(weighted.weights) == 4096
    artifact = esolangs.generate(language, table)
    for row in (0, 5000, 12287, 16383):
        assert artifact.evaluate(row_bits(row, 14)).answer == table[row]
