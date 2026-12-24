"""Tables whose interchangeable inputs count by class answer in every read order."""

import random

import pytest

import esolangs
from tests.support.witness_tables import row_bits

# ``-`` is ignored.  The last input shares the heavier weight in the first, the
# first read is not the unit weight in either, and once an ``a`` is set the
# third table's ``b`` inputs change nothing.
_ORDERS = {
    "abba-ab": lambda a, b: "0100101101110"[3 * a + b],
    "aabbaabb": lambda a, b: "0001011001101100111010011"[5 * a + b],
    "abbab": lambda a, b: str(b & 1 if a == 0 else a - 1),
}
_NAMES = """
    !dragon!eater!67!loves!eating!children!; ///; 1-866-025-4037; 3x; 6-5; _@/";
    A Painter Ant; Algebraic Programming Language; artppeice; B-tapemark; Back;
    Backstroke; Befunge; BFStack; Bitdeque; Bitwise Cyclic Tag; bit~; Bleh;
    Blindfolded Arithmetic; Boolfuck; brainfuck; BrainIf; Bruijndejx; Circlefuck;
    Clockwise; Collatz Multiverse; Container; CreativeScript v2; Cyclic tag; Decleq;
    Dimensional; EGL; Emblema; Eval; FALSE; Fargo; Fish; Flipscript; Forbin; Globe;
    Hot; IEBEL; im a queue; Inject; INTERCAL; Jumpless Language; Kiss; kxgxyo;
    LaserFuck; Line; Lorry; Markont; Minsky Swap; moar cheese :3;
    Monotonic Boolfuck; Nandypants; Nybbleist; oBrainfuck; OwO; Painfuck; Pilas;
    Qrain; Quassaunt; REFRACTRAN; Retrograde; ROTfuck; Shakespeare;
    SLOW ACV MAMMALIAN; Smallfuck; Smu; Sonata; StackFlow; Stisp; Suffolk;
    Super SNUSP; Taglate; Thue; Trml; Tubes; Underload; Unlambda; Unsquare;
    Vertical bar; Very logical esolang; Whitespace;
    Would you rather read IRC logs while dying in a trench
    or die in a trench while reading IRC logs?;
    Yayimhere-like esolang II
"""
_LANGUAGES = [" ".join(name.split()) for name in _NAMES.split(";")]


def _ones(row: str, order: str, name: str) -> int:
    return sum(bit == "1" for bit, c in zip(row, order, strict=True) if c == name)


@pytest.mark.parametrize("language", _LANGUAGES)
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


# A minus sign counts down: a comparison, one with its places interleaved and
# an ignored input, and a balance whose first and last inputs count down.
_SIGNED = {
    (8, 4, 2, 1, -8, -4, -2, -1): lambda total: total < 0,
    (-4, 4, 0, 2, -2, -1, 1): lambda total: total > 0,
    (-1, 1, 1, -1, 1, -1, 1, -1): lambda total: total in (-1, 0, 3),
}


@pytest.mark.parametrize("language", _LANGUAGES)
def test_signed_sums_answer_every_way_round(language: str) -> None:
    for weights, output in _SIGNED.items():
        n = len(weights)
        rows = [row_bits(row, n) for row in range(1 << n)]
        table = "".join(
            str(int(output(sum(w * x for w, x in zip(weights, bits, strict=True)))))
            for bits in rows
        )
        artifact = esolangs.generate(language, table)
        for row in {0, (1 << n) - 1, *random.Random(n).sample(range(1 << n), 14)}:
            assert artifact.evaluate(rows[row]).answer == table[row], (weights, row)


# Characters for two classes of six inputs, the first six and the last.
_CLASS_SIZES = {
    "6-5": 339,
    "Algebraic Programming Language": 72,
    "Back": 787,
    "Circlefuck": 113,
    "Dimensional": 206,
    "Globe": 283,
    "IEBEL": 655,
    "Inject": 185,
    "INTERCAL": 263,
    "kxgxyo": 819,
    "StackFlow": 1070,
    "Taglate": 155,
}


@pytest.mark.medium
@pytest.mark.parametrize("language", _CLASS_SIZES)
def test_two_classes_of_six_are_counted(language: str) -> None:
    table = "".join(
        str(int((3 * (row >> 6).bit_count() + (row & 63).bit_count() ** 2) % 5 < 2))
        for row in range(4096)
    )
    artifact = esolangs.generate(language, table)
    assert len(str(artifact.source)) == _CLASS_SIZES[language]
    for row in (0, 4095, *random.Random(12).sample(range(4096), 14)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row
