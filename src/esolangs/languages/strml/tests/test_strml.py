"""Tests for the StrML interpreter: the page's examples, then each decision."""

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import ExecutionBudgetError, HaltError
from esolangs.languages.strml.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _run(base: str, actions: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(base + "\n" + actions, io)
    return io.getvalue()


def test_the_page_concatenates_base_and_input() -> None:
    assert _run("seed", r"$\0![>_`]", "01") == "seed01"
    assert _run("ab", r"$\0![>_`]") == "ab"


def test_the_page_truth_machine() -> None:
    """Base ``0`` halts on ``0``; any other base writes ones forever."""
    assert _run("0", "0?[1>1]") == "0"
    with pytest.raises(ExecutionBudgetError):
        Language("StrML").run(
            "1\n0?[1>1]", limits=ExecutionLimits(max_steps=500)
        ).unwrap()


@pytest.mark.parametrize(
    ("base", "actions", "stdin", "output"),
    [
        ("a", ">b;z", "", "ab"),  # ';' halts before the rest
        ("a", "<b", "", "ba"),  # '<' at the start prepends '0'
        ("ab", "$<c<<d", "", "d0cb"),  # and inside the base only moves
        ("abc", r">\0", "", "a"),  # a null cuts at the index
        ("a", r"\0>x", "", "x"),  # '>' from an emptied base extends it
        ("b", "+>-", "", "c/"),
        ("1", "1?{a0?b}c", "", "c"),  # a test skips a whole group
        ("1", "1?0?ab", "", "b"),  # and a test is one instruction
        ("x", r"\1", "", "\x01"),  # an escaped digit is its code point
        ("x", "\\>", "", ">"),  # an escaped instruction is a write
        ("x", "`_", "a", ""),  # past the input reads null and cuts
        ("x", ",_", "a", ""),  # so does before it
        ("x", "/_", "ab", "b"),
        ("x", "a\n", "", "a"),  # one trailing newline ends the file
        ("x", "a\n\n", "", "\n"),
        ("x\r", "", "", "x"),  # a CRLF base line keeps no carriage return
        ("a", "\\a?{b}", "", "a"),  # an escaped letter tests itself
        ("ab", r"$>\0?{c}", "", "abc"),  # '>' past the end adds '0', not null
    ],
)
def test_instructions(base: str, actions: str, stdin: str, output: str) -> None:
    assert _run(base, actions, stdin) == output


@pytest.mark.parametrize(
    "source",
    [
        "0?",  # nothing to skip
        '"x"\n{0?}',
        '"x"\n_?a',  # the comparison example's unescaped test
        '"x"\n]',
        '"x"\n{a',
        '"x"\n[a]',
        '"x"\na\\',
        '"x"\n?a',
        "x",  # no base line
        "\0\na",  # a null in the base
    ],
)
def test_malformed_programs_are_refused(source: str) -> None:
    with pytest.raises(ValueError, match="StrML"):
        run(source, ScriptedIO(""))


@pytest.mark.parametrize("actions", [r"\0a", "\U0010ffff+"])
def test_invalid_writes_halt(actions: str) -> None:
    base = "\U0010ffff" if "+" in actions else "x"
    with pytest.raises(HaltError):
        _run(base, actions.removeprefix("\U0010ffff"))
