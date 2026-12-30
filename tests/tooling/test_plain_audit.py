"""Every optimization is listed and clears the bar, and plain programs are right."""

import importlib
import itertools
import random
import tomllib
from pathlib import Path

import pytest

from esolangs.registry import LANGUAGES
from scripts import plain_audit

GENERATORS = [
    name for name, declaration in LANGUAGES.items() if declaration.backend is not None
]


@pytest.mark.medium
@pytest.mark.parametrize("name", GENERATORS)
def test_plain_generators_answer_every_row(name) -> None:
    chosen = importlib.import_module(
        f"esolangs.languages.{LANGUAGES[name].runtime.interpreter}.tests.plain"
    )
    rng = random.Random(name)
    tables = ["".join(bits) for bits in itertools.product("01", repeat=4)]
    tables += ["01", "10", *(f"{rng.getrandbits(1 << n):0{1 << n}b}" for n in (3, 4))]
    tables = plain_audit.admitted(name, tables)
    assert tables
    for table in tables:
        n = len(table).bit_length() - 1
        rows = [[int(bit) for bit in f"{row:0{n}b}"] for row in range(len(table))]
        got = plain_audit.answers(name, chosen.plain, table, rows)
        assert "".join(got) == table


PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"


def _band(name: str, test: str) -> str | None:
    """A language's own band for one shared test: ``[test_bands]`` in its toml."""
    path = PACKAGES / LANGUAGES[name].id / "language.toml"
    if not path.exists():
        return None
    bands = tomllib.loads(path.read_text(encoding="utf-8")).get("test_bands", {})
    return bands.get(test)


@pytest.mark.medium
@pytest.mark.parametrize(
    "name",
    [
        pytest.param(name, marks=pytest.mark.slow)
        if _band(name, "every_optimization_is_listed") == "slow"
        else name
        for name in GENERATORS
    ],
)
def test_every_optimization_is_listed(name) -> None:
    """With each route in ``ROUTES`` off, the generator writes the plain program."""
    rng = random.Random(name)
    tables = ["".join(b) for n in (2, 4) for b in itertools.product("01", repeat=n)]
    tables += [f"{rng.getrandbits(1 << n):0{1 << n}b}" for n in (3, 4, 5, 6)]
    tables += [plain_audit.benchmark(6)[family] for family in ("parity", "greater")]
    assert plain_audit.unlisted(name, tables) == []


@pytest.mark.weekly
@pytest.mark.cost_evidence("a route that only takes over past six inputs, unlisted")
@pytest.mark.parametrize("name", GENERATORS)
def test_every_optimization_is_listed_at_eight_inputs(name) -> None:
    """As :func:`test_every_optimization_is_listed`, on the 12 benchmark tables."""
    _assert_listed(name, list(plain_audit.benchmark(8).values()))


def _assert_listed(name: str, tables: list[str]) -> None:
    assert plain_audit.unlisted(name, tables) == []


@pytest.mark.medium
def test_a_route_unlisted_only_at_eight_inputs_is_found(monkeypatch) -> None:
    """A difference from the plain program at n=8 passes tables of n<=6."""
    chosen = plain_audit.package("brainfuck", "tests.plain")
    plain = chosen.plain
    monkeypatch.setattr(
        chosen, "plain", lambda t: plain(t) + ("+" if len(t) == 256 else "")
    )
    _assert_listed("brainfuck", [plain_audit.benchmark(6)["parity"]])
    with pytest.raises(AssertionError):
        _assert_listed("brainfuck", [plain_audit.benchmark(8)["parity"]])


@pytest.mark.weekly
@pytest.mark.cost_evidence("an optimization that later work made worthless")
@pytest.mark.parametrize("name", GENERATORS)
def test_every_optimization_clears_the_bar(name) -> None:
    """Each route alone saves 10% on two tables or more: size, or steps for free."""
    found = plain_audit.price([name], 2)[name]
    assert [label for label, sizes in found.items() if isinstance(sizes, str)] == []
    assert plain_audit.failing(found) == []
    assert plain_audit.lengthened(found) == {}


def test_a_route_that_lengthens_one_program_is_found() -> None:
    """Neither the bar nor a canonical route's exemption from it shows one."""
    on = {("parity", 8): 50, ("select", 8): 50, ("sparse", 8): 106}
    off = {("parity", 8): 100, ("select", 8): 100, ("sparse", 8): 100}
    by_route = {"": on, "shared subtrees": off, "chunks": off}
    assert plain_audit.failing(by_route) == []
    found = {route: [("sparse", 8)] for route in ("shared subtrees", "chunks")}
    assert plain_audit.lengthened(by_route) == found
    assert plain_audit.lengthened({"": {**on, ("sparse", 8): 105}, "chunks": off}) == {}


def test_a_route_whose_removal_lengthens_a_guard_program_stays() -> None:
    """Under the bar, a route stays only if a guard program is over 5% longer off."""
    on = {("parity", 8): 100, ("select", 8): 100}
    guarded = {("random", 6): 100, ("ignored 0", 8): 100}
    by_route = {"": on, "rows": dict(on), plain_audit.GUARDED: guarded}
    assert plain_audit.failing(by_route) == ["rows"]
    by_route[plain_audit.GUARDED + "rows"] = {**guarded, ("random", 6): 106}
    assert plain_audit.failing(by_route) == []
    by_route[plain_audit.GUARDED + "rows"] = {**guarded, ("random", 6): 105}
    assert plain_audit.failing(by_route) == ["rows"]


def test_a_route_that_hurts_the_guard_set_more_than_it_helps_goes() -> None:
    """The guard is net: one program over 5% shorter does not excuse a worse set."""
    on = {("parity", 8): 100, ("select", 8): 100}
    guarded = {("random", 6): 100, ("ignored 0", 8): 100, ("prime", 8): 100}
    by_route = {"": on, "rows": dict(on), plain_audit.GUARDED: guarded}
    # Off: one 6% longer, two 4% shorter; the geomean on/off is above 1.
    off = {("random", 6): 106, ("ignored 0", 8): 96, ("prime", 8): 96}
    by_route[plain_audit.GUARDED + "rows"] = off
    assert plain_audit.failing(by_route) == ["rows"]
    # moar cheese's "named runs" (2026-12-30): off lengthens many guard
    # programs past 5%, on a few by 6-7%; on balance it helps, so it stays.
    off = {("random", 6): 94, ("ignored 0", 8): 112, ("prime", 8): 109}
    by_route[plain_audit.GUARDED + "rows"] = off
    assert plain_audit.failing(by_route) == []


def test_every_grid_language_is_measured_by_area() -> None:
    by_area = {name for name in GENERATORS if plain_audit.by_area(name)}
    category = {name: LANGUAGES[name].runtime.category for name in GENERATORS}
    assert {name for name in GENERATORS if category[name] == "grid_based"} <= by_area
