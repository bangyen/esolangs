"""The plain audit prices this generator's routes and sees one left unlisted."""

import pytest

from esolangs import generate
from esolangs.generation.grid import grid_area
from esolangs.languages.subleq import generator
from esolangs.languages.subleq.tests import plain
from scripts import plain_audit


def test_a_route_is_priced_with_it_switched_off() -> None:
    """The walk alone passes; a route that changes nothing does not."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(plain_audit, "ARITIES", (8,))
        patch.setattr(generator, "NOTHING", 0, raising=False)
        on = plain_audit.measure("Subleq", {})
        assert len(on) == 12
        walk = plain_audit.measure("Subleq", {"walk": plain.ROUTES["state walk"]})
        assert plain_audit.compare(on, walk)[1] >= 2
        idle = plain_audit.measure("Subleq", {"nothing": ("NOTHING", 1)})
    assert plain_audit.compare(on, idle) == (1.0, 0)
    assert not plain_audit.clears(on, idle)


def test_the_bar_needs_the_saving_and_two_tables() -> None:
    off = {(family, 8): 100 for family in "abcd"}
    one = {**off, ("a", 8): 10}
    assert not plain_audit.clears(one, off)
    assert plain_audit.clears({**one, ("b", 8): 99}, off)
    assert not plain_audit.clears({**off, ("a", 8): 90, ("b", 8): 90}, off)
    assert plain_audit.clears(off, {("a", 8): 100})


def test_switching_a_route_off_is_undone() -> None:
    before = generator.walks
    with plain_audit.switched_off(generator, "walks", ()):
        assert generator.walks("0110", 2) == ()
    with plain_audit.switched_off(generator, "walks", lambda table, n: [table, n]):
        assert generator.walks("0110", 2) == ["0110", 2]
    assert generator.walks is before


def test_an_unlisted_optimization_shows(monkeypatch) -> None:
    monkeypatch.setattr(plain, "plain", lambda t: generate("Subleq", t).source)
    monkeypatch.setattr(plain, "ROUTES", {})
    assert plain_audit.unlisted("Subleq", ["0110"]) == []
    monkeypatch.setattr(plain, "plain", lambda _: "0")
    assert plain_audit.unlisted("Subleq", ["0110"]) == ["0110"]


def test_a_program_is_measured_in_the_unit_its_language_declares(monkeypatch) -> None:
    """2D-Reverse is a grid counted in characters; Piet's generator is a folder."""
    monkeypatch.setattr(plain_audit, "ARITIES", (4,))
    table = plain_audit.benchmark(4)["greater"]
    for name, by_area in (("2D-Reverse", False), ("Tubes", True)):
        source = str(generate(name, table).source)
        area = grid_area(source)
        assert area != len(source)
        found = plain_audit.measure(name, {})["greater", 4]
        assert found == (area if by_area else len(source))
    assert len(plain_audit.measure("Piet", {})) == 12
