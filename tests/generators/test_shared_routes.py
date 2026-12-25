"""Routes many generators share, each on a table made for it.

The sizes are characters a program.
"""

import random

import pytest

import esolangs
from tests.support.witness_tables import row_bits

_DRAW = random.Random(3)
_FIRST, _SECOND = ([_DRAW.randrange(2) for _ in range(64)] for _ in range(2))
_RULES = {
    # One random table of six inputs xor another: two lookups in turn.
    "halves": lambda row: _FIRST[row >> 6] ^ _SECOND[row & 63],
    # Two numbers share a bit: few states once their halves lie in step.
    "held": lambda row: (row >> 6) & row & 63 != 0,
    # Two adjacent ones: a state machine walks the inputs.
    "machine": lambda row: row & row >> 1 > 0,
    # Inputs weigh 1 to 12: 79 sums, or 3,823 of least weights with signs.
    "weights": lambda row: 2 * sum(i + 1 for i in range(12) if row >> i & 1) > 78,
}
_SIZES = {
    "held": """
    ROTfuck: 387; ZTOALC L: 399
    """,
    "halves": """
    Emblema: 1028; Subleq: 704
    """,
    "machine": """
    1 + i: 88; 1-866-025-4037: 123; 3x: 225; 6-5: 85; _@/": 455; Back: 156; Bifunge:
    917; Bitdeque: 432; Bleh: 144; Boolfuck: 180; brainfuck: 129; BrainIf: 557;
    Chicken: 2809; Circlefuck: 106; Collatz Multiverse: 760; Container: 189; Decleq:
    238; EGL: 115; Emblema: 408; Eval: 159; FALSE: 32; Flipscript: 169; Forbin: 236;
    IEBEL: 156; Inject: 141; INTERCAL: 405; Lorry: 662; Markont: 878; Nandypants:
    132; oBrainfuck: 165; Painfuck: 74; Pilas: 106; Qrain: 217; ROTfuck: 1004; SLOW
    ACV MAMMALIAN: 5893; Smallfuck: 217; Sonata: 130; StackFlow: 758; Subleq: 133;
    Suffolk: 460; Taglate: 140; Tubes: 119; Unsquare: 160; Very logical esolang:
    554; Would you rather read IRC logs while dying in a trench or die in a trench
    while reading IRC logs?: 119; ZTOALC L: 307
    """,
    "weights": """
    ///: 430; 1-866-025-4037: 985; BFStack: 1015; Blindfolded Arithmetic: 857;
    Boolfuck: 382; Decleq: 783; Eval: 314; Hot: 682; Painfuck: 264; SLOW ACV
    MAMMALIAN: 4483; Suffolk: 2516; Underload: 232; Unlambda: 928
    """,
}
_CASES = [
    (route, *" ".join(pin.split()).rsplit(": ", 1))
    for route, pins in _SIZES.items()
    for pin in pins.split(";")
]


@pytest.mark.medium
@pytest.mark.parametrize(("route", "language", "size"), _CASES)
def test_a_shared_route_ships_its_size(route: str, language: str, size: str) -> None:
    table = "".join(str(int(_RULES[route](row))) for row in range(1 << 12))
    artifact = esolangs.generate(language, table)
    assert len(str(artifact.source)) == int(size)
    for row in (0, len(table) - 1, *random.Random(3).sample(range(len(table)), 30)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row
