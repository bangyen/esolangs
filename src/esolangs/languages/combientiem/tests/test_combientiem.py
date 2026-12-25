"""Tests for the Combientièm interpreter: one test per stated rule."""

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.combientiem.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_n_defines_and_d_ends_the_definition() -> None:
    # Undefined characters do nothing in Interp mode and are appended in Comp.
    assert _out("zNxhiD") == "hi"


def test_a_defined_character_prepends_its_string() -> None:
    # x expands to "NyQD", which then defines y.
    assert _out("NxNyQLDDx") == "Q"


def test_n_empties_the_entry_it_points_at() -> None:
    assert _out("NxabDNxcD") == "c"


def test_l_appends_the_next_character_literally() -> None:
    assert _out("NxLDLLD") == "DL"


def test_r_resumes_compiling_the_current_definition() -> None:
    assert _out("NxabDRcD") == "abc"


def test_m_defines_compilation_semantics() -> None:
    # (y, Comp) = "Z": inside a definition y sets Interp, prepends R then Z.
    # Z does nothing in Interp mode, R resumes compiling, and D ends it.
    assert _out("MyZDNxpyqD") == "pq"


def test_whitespace_is_appended_like_any_character() -> None:
    assert _out("Nx a\nD") == " a\n"


def test_the_initial_pointer_is_an_empty_entry() -> None:
    assert _out("abc") == ""


@pytest.mark.parametrize("code", ["N", "NxL", "M"])
def test_removing_from_an_empty_continuation_halts(code: str) -> None:
    with pytest.raises(HaltError):
        run(code, ScriptedIO())
