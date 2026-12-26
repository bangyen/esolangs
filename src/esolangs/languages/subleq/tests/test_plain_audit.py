"""The plain audit prices this generator's routes and sees one left unlisted."""

import pytest

from esolangs import generate
from esolangs.languages.subleq import generator
from esolangs.languages.subleq.tests import plain
from scripts import plain_audit


@pytest.mark.medium
def test_a_route_is_priced_with_it_switched_off() -> None:
    """The walk alone passes; a route that changes nothing does not."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(plain_audit, "ARITIES", (8,))
        patch.setattr(generator, "NOTHING", 0, raising=False)
        on = plain_audit.measure("Subleq", {})
        assert len(on) == 12 + len(plain_audit.RANDOM[1:])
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


def test_the_random_tables_pass_a_route_alone() -> None:
    n = plain_audit.ARITIES[-1]
    off = {(family, n): 100 for family in ("parity", *plain_audit.RANDOM)}
    assert plain_audit.clears(off | {(f, n): 90 for f in plain_audit.RANDOM}, off)
    assert not plain_audit.clears(off | {("random", n): 80}, off)


def test_the_random_tables_count_at_their_best_size() -> None:
    small, peak = (
        {(family, n): 100 for family in ("parity", *plain_audit.RANDOM)}
        for n in (12, plain_audit.PEAK)
    )
    off = small | peak
    saved = {(f, plain_audit.PEAK): 90 for f in plain_audit.RANDOM}
    assert plain_audit.clears(off | saved, off)
    assert plain_audit.compare(off | saved, off) == (1.0, 0)
    assert not plain_audit.clears(off, small)
    assert plain_audit.longer(off, off | saved) == 0


def test_as_many_random_rows_are_read_at_eight_inputs_as_at_twelve() -> None:
    """Three of the 48 tables at the bar do not carry the other 45."""
    counts = [len(plain_audit.random_tables(n)) for n in (8, 10, 12, 14)]
    assert counts == [48, 12, 3, 3]
    off = {(family, 8): 1000 for family in plain_audit.random_tables(8)}
    lucky = {(family, 8): 890 for family in plain_audit.RANDOM[:3]}
    assert not plain_audit.clears(off | lucky, off)
    assert plain_audit.clears(dict.fromkeys(off, 890), off)


def test_steps_save_a_route_only_when_no_program_is_longer() -> None:
    tables = [(family, 8) for family in "abcd"]
    on = dict.fromkeys(tables, 100)
    steps = {"": on, "idle": on, "steps: ": on, "steps: idle": on}
    assert plain_audit.failing(steps) == ["idle"]
    quick = steps | {"steps: idle": dict.fromkeys(tables, 200)}
    assert plain_audit.failing(quick) == []
    one = steps | {"steps: idle": {**on, ("a", 8): 900}}
    assert plain_audit.failing(one) == ["idle"]
    assert plain_audit.longer(on, {**on, ("a", 8): 99}) == 1


def test_steps_are_counted_to_the_halt() -> None:
    program = generate("Subleq", "0110")
    assert plain_audit.steps("Subleq", program, "0110") > 4


def test_switching_a_route_off_is_undone() -> None:
    before = generator.unbroken_walks
    with plain_audit.switched_off(generator, "unbroken_walks", ()):
        assert generator.unbroken_walks("0110", 2) == ()
    with plain_audit.switched_off(
        generator, "unbroken_walks", lambda table, n: [table, n]
    ):
        assert generator.unbroken_walks("0110", 2) == ["0110", 2]
    assert generator.unbroken_walks is before


def test_an_unlisted_optimization_shows(monkeypatch) -> None:
    monkeypatch.setattr(plain, "plain", lambda t: generate("Subleq", t).source)
    monkeypatch.setattr(plain, "ROUTES", {})
    assert plain_audit.unlisted("Subleq", ["0110"]) == []
    monkeypatch.setattr(plain, "plain", lambda _: "0")
    assert plain_audit.unlisted("Subleq", ["0110"]) == ["0110"]
