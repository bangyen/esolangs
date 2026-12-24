"""Routes many generators share, each on a table of twelve inputs made for it.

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
    # Two adjacent ones: a state machine walks the inputs.
    "machine": lambda row: row & row >> 1 > 0,
}
_SIZES = {
    "halves": """
    3x: 548; 6-5: 897; _@/": 2858; A Painter Ant: 2958; Algebraic Programming
    Language: 351; Back: 2080; Backstroke: 3587; Befunge: 260; Bitwise Cyclic Tag:
    4800; bit~: 1650; Bleh: 521; brainfuck: 862; cheeseburger: 1539; Chicken: 6092;
    Circlefuck: 323; Circuit Diagram: 885; Collatz Multiverse: 4187; Container:
    1526; CreativeScript v2: 644; Cyclic tag: 2505; Decleq: 1082; Dimensional: 462;
    EGL: 1644; Emblema: 538; FALSE: 228; Fish: 254; Flipscript: 1510; Forbin: 1196;
    FRACTRAN: 832; Globe: 818; IEBEL: 1061; im a queue: 1460; Inject: 362; INTERCAL:
    564; Jumpless Language: 1445; kxgxyo: 1714; LaserFuck: 4292; Lorry: 2024;
    Markont: 2062; Minsky Swap: 628; Nandypants: 766; oBrainfuck: 937; OwO: 2939;
    Pilas: 586; Qrain: 2569; Quassaunt: 2042; REFRACTRAN: 990; Retrograde: 713;
    ROTfuck: 1414; S*bleq: 892; Shakespeare: 3744; SLOW ACV MAMMALIAN: 8707;
    Smallfuck: 1414; Sonata: 339; StackFlow: 4026; Subleq: 704; Super SNUSP: 177;
    Taglate: 651; Tubes: 1674; Unsquare: 424; Vertical bar: 1408; Vines: 3164;
    Whitespace: 358; Would you rather read IRC logs while dying in a trench or die
    in a trench while reading IRC logs?: 955; Yayimhere-like esolang II: 3483;
    ZTOALC L: 2563
    """,
    "machine": """
    3x: 177; A Painter Ant: 2971; Algebraic Programming Language: 130; Back: 1406;
    bit~: 309; Bleh: 144; brainfuck: 129; cheeseburger: 911; Chicken: 2809;
    Circlefuck: 106; Collatz Multiverse: 1182; Container: 189; CreativeScript v2:
    679; Dimensional: 355; EGL: 115; FALSE: 83; Flipscript: 428; Forbin: 423; im a
    queue: 1672; Inject: 141; LaserFuck: 1562; Nandypants: 127; oBrainfuck: 840;
    OwO: 2605; Quassaunt: 1401; ROTfuck: 294; S*bleq: 214; Sonata: 130; StackFlow:
    758; Subleq: 133; Vertical bar: 2512; Would you rather read IRC logs while dying
    in a trench or die in a trench while reading IRC logs?: 1958; ZTOALC L: 289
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
    table = "".join(str(int(_RULES[route](row))) for row in range(4096))
    artifact = esolangs.generate(language, table)
    assert len(str(artifact.source)) == int(size)
    for row in (0, 4095, *random.Random(3).sample(range(4096), 30)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row
