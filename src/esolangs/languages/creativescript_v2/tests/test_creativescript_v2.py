"""Tests for the CreativeScript v2 interpreter."""

from pathlib import Path

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import HaltError
from esolangs.languages.creativescript_v2.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.cli_support import run_cli
from tests.support.vm_support import (
    assert_rejected_input_retry,
    assert_rejected_output_retry,
)

#: The page's equality program, as a function of two inputs.
EQUALS = """in! a
in! b
set! one 1
sub! a b diff
mul! diff diff sq
add! sq one sq_plus1
add! sq sq_plus1 temp
sub! temp one temp_minus1
div! temp_minus1 sq_plus1 neq
sub! one neq eq
out! eq"""


output = native_runner(run)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [(3, 3, "1"), (3, 4, "0"), (4, 3, "0"), (0, 0, "1"), (-2, 5, "0"), (7, -7, "0")],
)
def test_the_pages_equality_program_needs_floor_division(
    a: int, b: int, expected: str
) -> None:
    assert output(EQUALS, f"{a}\n{b}\n") == expected


@pytest.mark.medium
def test_say_prints_the_rest_of_the_line_and_a_plus_b_adds(
    monkeypatch, tmp_path: Path
) -> None:
    from esolangs.languages.creativescript_v2.tests.oracle_checks import (
        check_raw_creativescript_v2,
    )

    check_raw_creativescript_v2()
    assert output("say! Hello world!") == "Hello world!"
    api = Language("CreativeScript v2")
    path = tmp_path / "source"
    limits = ExecutionLimits(max_steps=4)
    for ending in ("\n", "\r\n"):
        source = ending.join(("say!", "  say! hello  \t", "say! world", ""))
        path.write_bytes(source.encode())
        expected = "hello  \tworld"
        assert api.run(source).unwrap().output == expected
        bounded = api.run(path, limits=limits)
        result = bounded.unwrap()
        assert (result.output, result.steps) == (expected, 3)
        assert api.prepare(path).run(limits=limits, isolated=True) == bounded
        result = run_cli("run", api.name, str(path))
        assert (result.returncode, result.stdout, result.stderr) == (0, expected, "")
    assert output("say! a\r") == "a"
    assert output("say! a\rsay! b") == "ab"
    assert output("say! a\x0c") == "a\x0c"
    assert output("in! a\nin! b\nadd! a b c\nout! c", "2\n40\n") == "42"
    for source, value, stdin, prefix in (
        ("say! ab", "ab", "", 0),
        ("in! a\nout! a", "123", "123", 1),
    ):
        assert_rejected_output_retry(
            "CreativeScript v2",
            source,
            value,
            value,
            prefix=prefix,
            stdin=stdin,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=(),
        )
    from esolangs.languages.creativescript_v2 import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "CreativeScript v2",
        "in! a\nout! a",
        interpreter,
        "_parse",
        monkeypatch,
        cases=(("17\n", "17"), ("29\n", "29"), ("-3\n", "-3")),
    )


def test_division_and_modulo_floor() -> None:
    code = "set! n -7\nset! d 2\ndiv! n d q\nmod! n d r\nout! q\nsay! ,\nout! r"
    assert output(code) == "-4,1"


@pytest.mark.medium
def test_rejected_number_stays_with_the_input_instruction() -> None:
    assert_rejected_input_retry(
        "CreativeScript v2", "in! a\nout! a", "oops 7", "7", "7", position=4, reads=1
    )


def test_division_by_zero_and_unset_variables_halt() -> None:
    with pytest.raises(HaltError):
        output("set! a 1\nset! z 0\ndiv! a z c")
    with pytest.raises(HaltError):
        output("out! never")


@pytest.mark.parametrize(
    ("code", "match"),
    [
        ("add! a 1 c", "needs a variable"),
        ("set! 3 4", "needs a variable"),
        ("jump! 2", "not a CreativeScript v2 command"),
        ("add! a b", "takes 3 operands"),
        ("out! 5", "needs a variable"),
    ],
)
def test_malformed_programs_are_refused(code: str, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        output(code)
