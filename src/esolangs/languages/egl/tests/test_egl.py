"""Unit tests for the EGL interpreter."""

import re
from functools import partial

import pytest

from esolangs import ExecutionLimits, ExecutionResult, HaltError, Language
from esolangs.languages.egl import interpreter as native
from esolangs.languages.egl.interpreter import _advance, _Machine, run
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import run_until_halt_or_cycle
from tests.interpreters.cursorless_io import CursorlessIO
from tests.interpreters.runner import run_program
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step
from tests.support.prepared_support import check_image_reuse

execute = partial(run_program, run, suppress_eof=False)


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        pytest.param("10,1:++(>+++++<-)>=", "10", id="documented_examples"),
        pytest.param("2,2:+>++v+++#", "|1|2|\n|0|3|\n", id="grid_output"),
        pytest.param("2,1:+(->)=", "0", id="loop_tests_its_declaration_cell"),
        # ``^`` is the only mover the documented examples never exercise.
        pytest.param("10,10:v+^+=", "1", id="upward_movement"),
        # A 5001-digit width (leading zeros) is still the valid width 1.
        ("0" * 5000 + "1,1:+=", "1"),
    ],
)
def test_output(code: str, expected: str) -> None:
    assert execute(code) == expected


@pytest.mark.medium
def test_character_input(monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs.languages.egl.tests.oracle_checks import (
        check_raw_egl,
    )

    check_raw_egl()
    assert execute("1,1:x=", "42\n") == "52"
    check_image_reuse(
        "EGL",
        "10,1:++(>+++++<-)>=",
        native,
        "_prepare_source",
        monkeypatch,
        cases=(("", "10"),) * 3,
    )
    _check_output_retry(monkeypatch)


def _check_output_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    api = Language("EGL")
    write = ScriptedIO._write
    limits = ExecutionLimits(max_steps=4)
    for source, output, steps, accepted in (
        ("1,1:+=+=", "12", 4, 0),
        ("1,1:+=+=", "12", 4, 1),
        ("1,1:+#", "|1|\n", 2, 2),
    ):
        complete = api.run(source, limits=limits).unwrap()
        assert (complete.output, complete.steps) == (output, steps)
        fault = HaltError("output refused")
        attempts = []

        def refuse_once(
            port, value, *, fault=fault, accepted=accepted, attempts=attempts
        ):
            attempts.append(value)
            if len(attempts) == 1:
                if accepted:
                    write(port, value[:accepted])
                raise fault
            write(port, value)

        with monkeypatch.context() as patch:
            patch.setattr(ScriptedIO, "_write", refuse_once)
            debugger = api.make_debugger(source)
            debugger.step()
            before = debugger.snapshot()
            with pytest.raises(HaltError, match="output refused") as caught:
                debugger.step()
            assert caught.value is fault
            assert fault.observation == ExecutionResult(
                output[:accepted], 0, 0, 0, steps=1
            )
            assert (debugger.snapshot() == before) is (accepted == 0)
            assert debugger.run(limits=limits) == "halted"
            assert debugger.observation == complete


def test_a_cursorless_read_loop_is_not_a_cycle() -> None:
    """Reads count in the snapshot: ``(x)`` runs to EOF, not a false cycle."""
    machine = _Machine("1,1:+(x)", CursorlessIO("aaaaaaaa"))
    with pytest.raises(EOFError):
        run_until_halt_or_cycle(machine)


def test_reflections() -> None:
    """A reflection negates modulo the grid."""
    assert execute("2,3:+|=%=_=") == "111"
    assert execute("1,4:v+_=") == "0"
    assert execute("4,1:>+|=") == "0"
    assert execute("4,4:v>+%=") == "0"


def test_transition_does_not_mutate_its_input() -> None:
    state = (0, 0, 0, (((0, 0),),), ())
    advanced, output = _advance(state, "+", {}, 2, 1)
    assert state == (0, 0, 0, (((0, 0),),), ())
    assert advanced == (1, 0, 0, (((1, 0),),), ())
    assert output is None


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("", "must begin"),
        ("0,1:", "dimensions must be positive"),
        ("1,1:(", "unmatched parenthesis"),
        ("1,1:>", "moved outside"),
    ],
)
def test_malformed_program(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        execute(code)


def test_a_close_without_an_open_is_rejected_at_the_transition() -> None:
    """``match_brackets`` rejects this at parse time, so only the pure
    transition can be asked what it does with a bare ``)``."""
    with pytest.raises(ValueError, match=re.escape("unmatched ')'")):
        _advance((0, 0, 0, (((0,) * 4,),), ()), ")", {}, 2, 2)


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("EGL", "2,1:~+~>~+~+~=~", comment)
