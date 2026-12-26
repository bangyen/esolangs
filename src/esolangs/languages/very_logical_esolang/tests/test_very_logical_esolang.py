"""Tests for the Very logical esolang interpreter."""

import pytest

from esolangs.exceptions import ArgumentError
from esolangs.languages.very_logical_esolang.interpreter import _Machine, run
from esolangs.languages.very_logical_esolang.tests import (
    very_logical_esolang_model as model,
)
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


@pytest.mark.parametrize("code", ["?(LO(LO)1)0", "``?```lo`lo10"])
def test_truth_machine(code: str) -> None:
    assert _out(code, "0") == "0"
    io = ScriptedIO("1")
    machine = _Machine(code, io)
    for _ in range(300):
        machine.step()
    assert not machine.halted
    assert io.getvalue().count("1") >= 20


@pytest.mark.parametrize("code", ["LI(LI)", "``li`li"])
def test_infinite_loop(code: str) -> None:
    machine = _Machine(code, ScriptedIO())
    for _ in range(500):
        machine.step()
    assert not machine.halted


def test_page_derivations() -> None:
    """B x y z = x (y z), T x y = y x, M x = x x via L and via O."""
    assert _out("C(G(CC)(GI))10I") == "10"
    assert _out("CII1(0I)") == "10"
    assert _out("LI(1)I") == "11"
    assert _out("OI(1)I") == "11"
    assert _out("G1(0)(I)(I)I") == "10"


def test_select_and_eof() -> None:
    assert _out("?10I", "1") == "1"
    assert _out("?10I", "0") == "0"
    assert _out("?10I", "") == ""
    assert _out("?10I", "\n1") == ""


def test_stuck_head_normalizes_arguments_left_to_right() -> None:
    assert _out("C(0)(1)") == "01"
    assert _out("``c`1i`0i") == "10"


def test_malformed_programs(subtests: pytest.Subtests) -> None:
    for code in ["", "(", "I)", "K", "``c", "ii", "Ci", "`I`ii"]:
        with (
            subtests.test(code=code),
            pytest.raises(ValueError, match=r"combinator|match|expression|backtick"),
        ):
            run(code, ScriptedIO())


def test_non_binary_input() -> None:
    with pytest.raises(ArgumentError):
        run("?10I", ScriptedIO("2"))


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    examples = ["LI(LI)", "``li`li", "?(LO(LO)1)0", "``?```lo`lo10"]
    examples += ["C(G(CC)(GI))01I", "CI01", "LI0", "OI1"]  # the page's derivations
    name = "Very logical esolang"
    corpus = [*model.programs(206095, 1500, examples), *generated(name, 1, 60)]
    # Control: a copy whose `O` rewrites as `L`.
    broken = broken_copy(model, "(y, (x, y))", "(x, (y, y))")
    kinds = match_model(name, model.run, corpus, 2000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 50
    assert kinds["caught"] > 100
