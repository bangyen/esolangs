"""The plain audit prices this generator's routes and sees a wrong answer."""

import random

import pytest

from esolangs.languages.subleq import generator
from esolangs.languages.subleq.tests import plain
from scripts import plain_audit


def test_audit_prices_each_route_and_the_idle_ones_together(capsys) -> None:
    """Subleq's rows are each covered by another; only together do they count."""
    assert (
        plain_audit.main(["Subleq", "--arity", "6", "--tables", "2", "--seconds", "0"])
        == 0
    )
    out = capsys.readouterr().out
    assert "0 rows wrong" in out
    walk = next(line for line in out.splitlines() if "state walk" in line)
    assert "over the bar on" in walk
    assert "adjacent ones" in walk
    assert "under the bar" in out


def test_a_route_idle_at_both_arities_is_tried_at_the_others() -> None:
    """Time that runs out is reported, not passed over."""
    routes = {"state walk": [("walks", ())], "nothing": [("ARITY_FREE", 0)]}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(generator, "ARITY_FREE", 0, raising=False)
        lines = plain_audit.widely("Subleq", generator, routes, [5, 6], 1847, 60)
    head, walk, idle = lines
    assert "OUT OF TIME" not in head
    assert "over the bar on" in walk
    assert idle.endswith("IDLE")
    (short, *_) = plain_audit.widely("Subleq", generator, routes, [5, 6], 1847, 0)
    assert "OUT OF TIME, only 0 of" in short


def test_every_arity_has_tables_of_its_size() -> None:
    for n in (1, 2, 3, 4, 9):
        for family, table in plain_audit.wide_tables(n, random.Random(n)):
            assert len(table) == 1 << n, family
            assert set(table) <= {"0", "1"}, family


def test_switching_a_route_off_is_undone() -> None:
    before = generator.walks
    with plain_audit.switched_off(generator, "walks", ()):
        assert generator.walks("0110", 2) == ()
    assert generator.walks is before


def test_audit_says_when_the_plain_program_is_smaller(monkeypatch, capsys) -> None:
    monkeypatch.setattr(plain, "plain", lambda _: "0")
    monkeypatch.setattr(plain, "ROUTES", {})
    plain_audit.main(["Subleq", "--arity", "4", "--tables", "1", "--seconds", "0"])
    assert "PLAIN IS SMALLER on random, parity" in capsys.readouterr().out


def test_audit_fails_on_a_wrong_answer(monkeypatch, capsys) -> None:
    right = plain.plain
    monkeypatch.setattr(plain, "plain", lambda t: right(t[::-1]))
    monkeypatch.setattr(plain, "ROUTES", {})
    assert (
        plain_audit.main(["Subleq", "--arity", "5", "--tables", "1", "--seconds", "0"])
        == 1
    )
    assert " 0 rows wrong" not in capsys.readouterr().out
