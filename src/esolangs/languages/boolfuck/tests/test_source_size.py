"""Octet prices and worst-case witnesses for the tree and gate race."""

import pytest

from checks.certification.resource_evidence import resource_bounds
from esolangs import Language
from esolangs.generation.shared_flag import _FlagTree, _tape_dialect
from esolangs.languages.boolfuck import generator
from esolangs.languages.boolfuck.tests.source_size import size_witness
from tests.support.generator_support import assert_saved_rows


def _octet(word: str) -> tuple[int, int]:
    """Emit both bodies from cell -1 and charge their return to that cell."""
    emitter = generator._Emitter(result=6, carrier=3)
    emitter.pos = -1
    gates = generator._GateTree(word, {"and": 3, "xor": 5}, emitter)
    gates.node(0, 0, 8)
    gate = emitter.count + emitter.pos + 1
    if word == word[0] * 8:
        return 15 * int(word[0]), gate
    tree = _FlagTree(
        word,
        3,
        (0, 1, 2),
        6,
        (),
        (),
        _tape_dialect(flip=True),
        binary_leaves=False,
        fold_zero=True,
        pos=-1,
        analysis=None,
    )
    tree.node(0, 0)
    return tree.count + tree.pos + 1, gate


def test_octet_price_frontier() -> None:
    near = {}
    longest = {}
    for value in range(256):
        word = f"{value:08b}"
        tree, gates = _octet(word)
        deficit = 3249 - 13 * tree - 42 * gates
        assert deficit >= 0
        if deficit <= 57:
            near[word] = (tree, gates)
        if tree > 103:
            longest[word] = tree
    assert longest == {"01101001": 106, "10010110": 106}
    assert near == {
        "11110000": (27, 69),
        "10111111": (69, 56),
        "11111011": (69, 56),
        "10011111": (72, 55),
        "11111001": (72, 55),
        "11101111": (69, 55),
        "11111110": (69, 55),
    }


@pytest.mark.parametrize("n", [1, 2, 3, 4, 7, 8, 9, 12, 14])
def test_source_witness(n: int) -> None:
    table = size_witness(n)
    language = Language("Boolfuck")
    artifact = language.generate(table)
    assert len(artifact.source) == resource_bounds("Boolfuck")["scaling"].formula(n, "")
    assert_saved_rows(
        language,
        artifact,
        table,
        (0, table.index("0"), table.index("1"), len(table) - 1),
    )


@pytest.mark.parametrize(
    ("kinds", "tail_chars", "max_charge"),
    [(("and", "xor"), 86, 63), (("and",), 39, 57), (("xor",), 41, 56)],
)
def test_four_row_dispatch_prices(
    kinds: tuple[generator._Kind, ...], tail_chars: int, max_charge: int
) -> None:
    # At n=2 the tail starts on cell 1. Translating the entire leaf right
    # only lengthens the move from root flag 1 to the first pending flag.
    flags = {kind: 1 + 2 * i for i, kind in enumerate(kinds)}
    e = generator._Emitter(result=4, carrier=1)
    e.pos = 1
    gates = generator._GateTree("0110", flags, e)
    tails: dict[int | None, int] = dict.fromkeys((None, *flags.values()), 0)
    for kind in kinds:
        distance, active = generator._gate_tail(gates, kind)
        for target in tails:
            tails[target] += distance + (active if target == flags[kind] else 1)
    assert e.count == tail_chars

    charges = []
    for i in range(16):
        word = f"{i:04b}"
        gate = generator._normal(word)[0]
        if gate is None or gate in flags:
            e = generator._Emitter(result=4, carrier=1)
            e.pos = -1
            leaf = generator._GateTree(word, flags, e).node(0, 0, 4)
            charges.append(leaf.evaluate(tails) + e.pos + 1)
    assert max(charges) == max_charge


@pytest.mark.parametrize("n", [1, 2, 3])
def test_small_exhaustive(n: int) -> None:
    from tests.proofs.test_scaling_formulas import check_exhaustive_size

    check_exhaustive_size("Boolfuck", n)
