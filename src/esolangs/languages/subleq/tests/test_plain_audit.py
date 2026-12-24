"""The plain audit prices this generator's routes and sees a wrong answer."""

from esolangs.languages.subleq import generator
from esolangs.languages.subleq.tests import plain
from scripts import plain_audit


def test_audit_prices_each_route_and_the_idle_ones_together(capsys) -> None:
    """Subleq's rows are each covered by another; only together do they count."""
    assert plain_audit.main(["Subleq", "--arity", "6", "--tables", "2"]) == 0
    out = capsys.readouterr().out
    assert "0 rows wrong" in out
    walk = next(line for line in out.splitlines() if "state walk" in line)
    assert "over the bar on" in walk
    assert "adjacent ones" in walk
    assert "under the bar" in out


def test_switching_a_route_off_is_undone() -> None:
    before = generator.walks
    with plain_audit.switched_off(generator, "walks", ()):
        assert generator.walks("0110", 2) == ()
    assert generator.walks is before


def test_audit_fails_on_a_wrong_answer(monkeypatch, capsys) -> None:
    right = plain.plain
    monkeypatch.setattr(plain, "plain", lambda t: right(t[::-1]))
    monkeypatch.setattr(plain, "ROUTES", {})
    assert plain_audit.main(["Subleq", "--arity", "5", "--tables", "1"]) == 1
    assert " 0 rows wrong" not in capsys.readouterr().out
