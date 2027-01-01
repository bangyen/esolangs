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


def test_an_infinite_loop_is_a_proven_cycle() -> None:
    from esolangs.vm import run_until_halt_or_cycle

    # The snapshot drops the run text, without which no pass would repeat.
    assert run_until_halt_or_cycle(_Machine("(:^):^", ScriptedIO("")), 1000) is False
    assert run_until_halt_or_cycle(_Machine("(x)S", ScriptedIO("")), 1000) is True


def test_halted_step_is_a_noop() -> None:
    machine = _Machine("", ScriptedIO(""))
    before = machine.snapshot()
    machine.step()
    assert machine.snapshot() == before


def test_pure_advance_accepts_a_halt_and_refuses_bare_whitespace() -> None:
    """The page: anything whose behaviour isn't given is an error."""
    assert _advance(("", 0, None)) == (("", 0, None), None)
    assert _run("(\n)!(a b)S") == "a b"
    for source in (" ", "\n", "\t", "(x)S\n"):
        with pytest.raises(HaltError):
            _run(source)


def test_invalid_programs_and_underflow_are_errors(subtests: pytest.Subtests) -> None:
    for source in ["!", "*", "^", "S", ")", "("]:
        with subtests.test(source=source), pytest.raises(HaltError):
            _run(source)
