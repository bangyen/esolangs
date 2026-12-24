"""Every optimization is listed and clears the bar, and plain programs are right."""

import importlib
import itertools
import random

import pytest

from esolangs.registry import LANGUAGES
from scripts import plain_audit

PLAIN = [
    name
    for name, declaration in LANGUAGES.items()
    if (
        plain_audit.ROOT
        / "src/esolangs/languages"
        / declaration.runtime.interpreter
        / "tests/plain.py"
    ).exists()
]


@pytest.mark.parametrize("name", PLAIN)
def test_plain_generators_answer_every_row(name) -> None:
    chosen = importlib.import_module(
        f"esolangs.languages.{LANGUAGES[name].runtime.interpreter}.tests.plain"
    )
    rng = random.Random(name)
    tables = ["".join(bits) for bits in itertools.product("01", repeat=4)]
    tables += ["01", "10", *(f"{rng.getrandbits(1 << n):0{1 << n}b}" for n in (3, 4))]
    for table in tables:
        n = len(table).bit_length() - 1
        for row, right in enumerate(table):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            got = plain_audit.answer(name, chosen.plain, table, bits)
            assert got == right, (table, row)


#: Packages with an optimization still unlisted or under the bar.  Only take
#: names out: an entry whose tests would pass fails as a stale one.
PENDING = frozenset(
    """
a_painter_ant
algebraic_programming_language
artppeice
at_slash_quote
b_tapemark
back
backstroke
befunge
bfstack
bifunge
bit_tilde
bitdeque
bitwise_cyclic_tag
bleh
blindfolded_arithmetic
boolfuck
brainfuck
brainif
bruijndejx
caballo
cheeseburger
chicken
circlefuck
circuit_diagram
clockwise
cod
collatz_multiverse
combientiem
container
creativescript_v2
cyclic_tag
decleq
dimensional
dragon_eater_67_loves_eating_children
egl
emblema
eval
false
fargo
fish
flipscript
forbin
fractran
globe
hot
iebel
im_a_queue
inject
intercal
irc_trench
jumpless_language
kiss
kxgxyo
laserfuck
line
lorry
malbolge
markont
minsky_swap
moar_cheese_3
monotonic_boolfuck
nandypants
nybbleist
obrainfuck
one_866_025_4037
one_i
owo
painfuck
piet
pilas
q_bal
qrain
quassaunt
refractran
retrograde
rotfuck
s_bleq
sendstuff
shakespeare
six_five
slashes
slow_acv_mammalian
smallfuck
smu
sonata
stackflow
stisp
subleq
suffolk
super_snusp
taglate
three_x
thue
trml
tubes
turing_code
two_d_reverse
unary
underload
unlambda
unsquare
vertical_bar
very_logical_esolang
vines
whitespace
yayimhere_like_esolang_ii
ztoalc_l
""".strip().splitlines()
)
GENERATORS = [
    name for name, declaration in LANGUAGES.items() if declaration.backend is not None
]


def _package(name: str) -> str:
    return LANGUAGES[name].runtime.interpreter


def _pending(name: str) -> list[pytest.MarkDecorator]:
    reason = "an optimization is unlisted"
    return (
        [pytest.mark.xfail(strict=True, reason=reason)]
        if _package(name) in PENDING
        else []
    )


@pytest.mark.parametrize(
    "name", [pytest.param(name, marks=_pending(name)) for name in GENERATORS]
)
def test_every_optimization_is_listed(name) -> None:
    """With each route in ``ROUTES`` off, the generator writes the plain program."""
    rng = random.Random(name)
    tables = ["".join(b) for n in (2, 4) for b in itertools.product("01", repeat=n)]
    tables += [f"{rng.getrandbits(1 << n):0{1 << n}b}" for n in (3, 4, 5, 6)]
    tables += [plain_audit.benchmark(6)[family] for family in ("parity", "greater")]
    assert plain_audit.unlisted(name, tables) == []


@pytest.mark.weekly
@pytest.mark.cost_evidence("an optimization that later work made worthless")
@pytest.mark.parametrize("name", GENERATORS)
def test_every_optimization_clears_the_bar(name) -> None:
    """Each route alone saves 10% on the benchmark, on two tables or more."""
    if _package(name) in PENDING:
        pytest.skip("not listed yet")
    sizes = plain_audit.price([name], 2)[name]
    on = sizes.pop("")
    under = [route for route, off in sizes.items() if not plain_audit.clears(on, off)]
    assert set(under) - plain_audit.CANONICAL == set()


def test_every_grid_language_is_measured_by_area() -> None:
    by_area = {name for name in GENERATORS if plain_audit.by_area(name)}
    category = {name: LANGUAGES[name].runtime.category for name in GENERATORS}
    assert {name for name in GENERATORS if category[name] == "grid_based"} <= by_area
