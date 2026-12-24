"""The plain generators are right, and the audit sees what it switches off."""

import importlib
import itertools
import random

import pytest

import esolangs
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
        program = chosen.plain(table)
        for row, answer in enumerate(table):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            stdin = esolangs.encode_inputs(name, bits, truth_table=table)
            ran = esolangs.Language(name).run(program, stdin=stdin)
            assert ran.observation.output == answer, (table, row)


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
    from esolangs.languages.subleq import generator

    before = generator.walks
    with plain_audit.switched_off(generator, "walks", ()):
        assert generator.walks("0110", 2) == ()
    assert generator.walks is before


def test_audit_fails_on_a_wrong_answer(monkeypatch, capsys) -> None:
    from esolangs.languages.subleq.tests import plain

    right = plain.plain
    monkeypatch.setattr(plain, "plain", lambda t: right(t[::-1]))
    monkeypatch.setattr(plain, "ROUTES", {})
    assert plain_audit.main(["Subleq", "--arity", "5", "--tables", "1"]) == 1
    assert " 0 rows wrong" not in capsys.readouterr().out
