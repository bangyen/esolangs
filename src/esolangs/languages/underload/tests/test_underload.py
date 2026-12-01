"""Underload stack and program-splicing semantics."""

from functools import partial

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.underload.interpreter import _advance, _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import run_program

_run = partial(run_program, run, suppress_eof=False)


def test_push_output_and_nested_elements(monkeypatch) -> None:
    from tests.support.vm_support import assert_rejected_output_retry

    assert _run("((x))S") == "(x)"
    assert_rejected_output_retry(
        "Underload",
        "(ab)S(cd)S",
        "ab",
        "abcd",
        prefix=1,
        monkeypatch=monkeypatch,
        unchanged_if_unwritten=True,
        following_writes=("cd",),
    )


def test_stack_commands() -> None:
    from esolangs.languages.underload.tests.oracle_checks import check_raw_underload

    check_raw_underload()
    assert _run("(a)(b)~SS") == "ab"
    assert _run("(a):SS") == "aa"
    assert _run("(a)(b)*S") == "ab"
    assert _run("(a)aS") == "(a)"
    assert _run("(discard)!()S") == ""


def test_evaluation_splices_the_program_next() -> None:
    assert _run("((yes)S)^((no)S)^") == "yesno"


def test_infinite_loop_has_a_repeating_machine_state_shape() -> None:
    machine = _Machine("(:^):^", ScriptedIO(""))
    for _ in range(12):
        machine.step()
    assert not machine.halted
    assert machine.stack


def test_halted_step_is_a_noop() -> None:
    machine = _Machine("", ScriptedIO(""))
    before = machine.snapshot()
    machine.step()
    assert machine.snapshot() == before


def test_pure_advance_accepts_a_halt_and_whitespace() -> None:
    assert _advance(("", 0, None)) == (("", 0, None), None)
    assert _run(" \n") == ""


@pytest.mark.parametrize("source", ["!", "*", "^", "S", ")", "("])
def test_invalid_programs_and_underflow_are_errors(source: str) -> None:
    with pytest.raises(HaltError):
        _run(source)
