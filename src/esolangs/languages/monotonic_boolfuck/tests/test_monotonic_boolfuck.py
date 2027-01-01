"""Monotonic Boolfuck conventions and the generator's walk."""

import pytest

from esolangs.languages.monotonic_boolfuck import generator
from esolangs.languages.monotonic_boolfuck.generator import monotonic_boolfuck
from esolangs.languages.monotonic_boolfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_lifecycle import check_byte_lifecycle, check_final_byte_retry
from tests.support.comments import COMMENT_IDS, COMMENTS, assert_comment_takes_no_step
from tests.support.raises import assert_rejected_with_hint
from tests.support.witness_tables import witnesses

out = native_runner(run)


def test_conventions(subtests: pytest.Subtests) -> None:
    for code, stdin, expected in [
        ("1;", "", "\x01"),
        ("11;", "", "\x01"),
        (";", "", "\x00"),
        ("<1;>;<;", "", "\x05"),
        (",;>" * 8, "A", "A"),
        (",;" * 8, "A", "\xff"),  # the set cell swallows the rest,
        # A set bit consumes input without storing it.
        ("1" + ",;" * 8, "\xff", "\xff"),
        # A clear bit stays clear on a 0 and sets on a 1.
        (",;,;", "\x02", "\x02"),
        ("[;]1;", "", "\x01"),
        ("1>;<;", "", "\x02"),
        ("ignored text", "", ""),
    ]:
        with subtests.test(code=code, stdin=stdin, expected=expected):
            assert out(code, stdin) == expected


@pytest.mark.medium
def test_closing_bracket_retests_its_opener() -> None:
    """``]`` is unconditional: the cell it leaves on, not the loop's, decides."""
    from esolangs.languages.monotonic_boolfuck.tests.oracle_checks import (
        check_raw_monotonic,
    )

    check_raw_monotonic()
    assert out("1[>]<;") == "\x01"
    assert out("1[>]>;") == "\x00"


@pytest.mark.medium
def test_hints_for_bad_programs() -> None:
    assert_rejected_with_hint("Monotonic Boolfuck", "[", "close this '[' with ']'")


@pytest.mark.parametrize("n", [1, 2, 3])
def test_all_tables_up_to_three_inputs(n: int) -> None:
    for table in witnesses(n):
        code = monotonic_boolfuck(table)
        for row in range(1 << n):
            assert out(code, f"{row:0{n}b}") == table[row]


def test_nodes_diverge_by_pointer_not_by_flag() -> None:
    """A tested input is one read and a pair of loops; an ignored one tests nothing."""
    # A node is two loops: the root and two below it, then input 0 alone.
    assert generator._tree("0110", 2).count("[") == 6
    assert generator._tree("0011", 2).count("[") == 2
    assert out(monotonic_boolfuck("0101"), "11") == "1"  # ignores the first input
    assert out(monotonic_boolfuck("0101"), "10") == "0"


@pytest.mark.medium
def test_declared_byte_lifecycle(monkeypatch) -> None:
    check_byte_lifecycle("Monotonic Boolfuck", "1")
    check_final_byte_retry("Monotonic Boolfuck", "1", monkeypatch)
    from esolangs.runtime.brackets import BracketProgram
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Monotonic Boolfuck", ",;>" * 8, BracketProgram, "parse", monkeypatch
    )
    check_image_reuse(
        "Monotonic Boolfuck",
        "1;",
        BracketProgram,
        "parse",
        monkeypatch,
        cases=(("", "\x01"), ("", "\x01"), ("", "\x01")),
    )


@pytest.mark.parametrize("comment", COMMENTS, ids=COMMENT_IDS)
def test_a_comment_takes_no_step(comment: str) -> None:
    assert_comment_takes_no_step("Monotonic Boolfuck", "~1~;~>~;~", comment)
