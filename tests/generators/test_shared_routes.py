"""Routes many generators share, each on a table made for it.

The sizes are characters a program.
"""

import random

import pytest

import esolangs
from tests.support.witness_tables import row_bits

_DRAW = random.Random(3)
_FIRST, _SECOND = ([_DRAW.randrange(2) for _ in range(64)] for _ in range(2))
_THIRDS = [[_DRAW.randrange(2) for _ in range(32)] for _ in range(3)]
_RULES = {
    # One random table of six inputs xor another: two lookups in turn.
    "halves": lambda row: _FIRST[row >> 6] ^ _SECOND[row & 63],
    # Two numbers share a bit: few states once their halves lie in step.
    "held": lambda row: (row >> 6) & row & 63 != 0,
    # Three random tables of five inputs xored: each lookup reads the last's bit.
    "thirds": lambda row: (
        _THIRDS[0][row >> 10] ^ _THIRDS[1][row >> 5 & 31] ^ _THIRDS[2][row & 31]
    ),
    # Two adjacent ones: a state machine walks the inputs.
    "machine": lambda row: row & row >> 1 > 0,
    # Inputs weigh 1 to 12: 79 sums, or 3,823 of least weights with signs.
    "weights": lambda row: 2 * sum(i + 1 for i in range(12) if row >> i & 1) > 78,
}
_SIZES = {
    "held": """
    _@/": 911; Befunge: 112; Boolfuck: 304; brainfuck: 191; BrainIf: 914; Caballo:
    100; Circlefuck: 245; Container: 443; FALSE: 68; Inject: 194; Monotonic
    Boolfuck: 535; oBrainfuck: 221; Painfuck: 114; ROTfuck: 387; Smallfuck: 346;
    StackFlow: 1063; Suffolk: 686; Whitespace: 221
    """,
    "halves": """
    3x: 548; 6-5: 897; _@/": 2858; A Painter Ant: 2046; Algebraic Programming
    Language: 351; Back: 2026; Backstroke: 3587; Befunge: 260; Bitwise Cyclic Tag:
    4800; bit~: 1650; Bleh: 521; brainfuck: 862; cheeseburger: 1539; Chicken: 6092;
    Circlefuck: 323; Circuit Diagram: 885; Collatz Multiverse: 4187; Container:
    1526; CreativeScript v2: 644; Cyclic tag: 2505; Decleq: 1082; Dimensional: 461;
    EGL: 1644; Emblema: 538; FALSE: 228; Fish: 254; Flipscript: 1400; Forbin: 1196;
    FRACTRAN: 832; Globe: 818; IEBEL: 736; im a queue: 1460; Inject: 362; INTERCAL:
    564; Jumpless Language: 1445; kxgxyo: 1714; LaserFuck: 4292; Lorry: 2024;
    Markont: 2062; Minsky Swap: 628; Nandypants: 766; oBrainfuck: 937; OwO: 2939;
    Pilas: 586; Qrain: 2569; Quassaunt: 2042; REFRACTRAN: 990; Retrograde: 713;
    ROTfuck: 1414; S*bleq: 892; Shakespeare: 3744; SLOW ACV MAMMALIAN: 8707;
    Smallfuck: 1414; Sonata: 339; StackFlow: 4026; Subleq: 704; Super SNUSP: 177;
    Taglate: 478; Tubes: 1674; Unsquare: 424; Vertical bar: 1408; Vines: 3164;
    Whitespace: 358; Would you rather read IRC logs while dying in a trench or die
    in a trench while reading IRC logs?: 955; Yayimhere-like esolang II: 3303;
    ZTOALC L: 2563
    """,
    "thirds": """
    3x: 485; _@/": 3109; A Painter Ant: 2035; Back: 2620; bit~: 1169; brainfuck:
    1038; cheeseburger: 1641; Chicken: 7730; Circlefuck: 370; Collatz Multiverse:
    5028; Dimensional: 600; FALSE: 223; FRACTRAN: 698; im a queue: 1170; LaserFuck:
    4132; oBrainfuck: 1136; OwO: 4534; Q-BAL: 141; Quassaunt: 1780; ROTfuck: 1733;
    Shakespeare: 3706; Sonata: 344; Super SNUSP: 199; Vertical bar: 1074; Vines:
    3147; Whitespace: 384; Would you rather read IRC logs while dying in a trench or
    die in a trench while reading IRC logs?: 827
    """,
    "machine": """
    ///: 106; 1 + i: 86; 1-866-025-4037: 123; 2D-Reverse: 167; 3x: 177; 6-5: 85;
    _@/": 455; A Painter Ant: 2971; Algebraic Programming Language: 130; artppeice:
    1089; Back: 156; Bifunge: 797; Bitdeque: 432; bit~: 309; Bleh: 144; Boolfuck:
    180; brainfuck: 129; BrainIf: 557; Bruijndejx: 94; cheeseburger: 911; Chicken:
    2809; Circlefuck: 106; Circuit Diagram: 1118; Collatz Multiverse: 740;
    Container: 189; CreativeScript v2: 679; Decleq: 238; Dimensional: 355; EGL: 115;
    Emblema: 405; Eval: 129; FALSE: 30; Fargo: 130; Flipscript: 169; Forbin: 191;
    FRACTRAN: 298; Globe: 423; IEBEL: 150; im a queue: 855; Inject: 141; INTERCAL:
    403; LaserFuck: 1562; Lorry: 662; Markont: 878; Minsky Swap: 175; Monotonic
    Boolfuck: 306; Nandypants: 127; oBrainfuck: 164; OwO: 2605; Painfuck: 74;
    Pilas: 104; Qrain: 217; Quassaunt: 1401; ROTfuck: 294; S*bleq: 214;
    SendStuff: 328; SLOW ACV MAMMALIAN: 5893; Smallfuck: 204; Smu: 169; Sonata: 130;
    StackFlow: 758; Stisp: 136; Subleq: 133; Suffolk: 460; Taglate: 140; Trml: 48;
    Tubes: 119; Unsquare:
    160; Vertical bar: 167; Very logical esolang: 467; Would you rather read IRC
    logs while dying in a trench or die in a trench while reading IRC logs?: 99;
    ZTOALC L: 289
    """,
    "weights": """
    !dragon!eater!67!loves!eating!children!: 2384; ///: 430; 1-866-025-4037: 985;
    artppeice: 1729; Backstroke: 1763; BFStack: 903; Blindfolded Arithmetic: 683;
    Boolfuck: 382; Decleq: 783; Eval: 314; Hot: 682; Kiss: 3884; Minsky Swap: 487;
    Monotonic Boolfuck: 521; Painfuck: 264; Pilas: 1376; SLOW ACV MAMMALIAN: 7503;
    Sonata: 335; Suffolk: 2516;
    Thue: 493; Underload: 232; Unlambda: 922; Very logical esolang: 4502; Yayimhere-like
    esolang II: 8021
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
    n = 15 if route == "thirds" else 12
    table = "".join(str(int(_RULES[route](row))) for row in range(1 << n))
    artifact = esolangs.generate(language, table)
    assert len(str(artifact.source)) == int(size)
    for row in (0, len(table) - 1, *random.Random(3).sample(range(len(table)), 30)):
        assert artifact.evaluate(row_bits(row, n)).answer == table[row], row
