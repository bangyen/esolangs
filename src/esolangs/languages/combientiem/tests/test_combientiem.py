"""Tests for the Combientièm interpreter: one test per stated rule."""

import json
import re
from pathlib import Path

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.combientiem.interpreter import run
from esolangs.languages.combientiem.tests import combientiem_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _out(code: str) -> str:
    """The current definition, read from the state printed at exit."""
    io = ScriptedIO()
    run(code, io)
    found = _CURRENT.findall(io.getvalue())
    assert len(found) == 1
    return json.loads(found[0])


#: The bracketed entry on the dictionary line: the current definition.
_STRING = r'"(?:[^"\\]|\\.)*"'
_CURRENT = re.compile(
    rf"^Dictionary:.* \[\({_STRING}, \w+\) = ({_STRING})\]", re.MULTILINE
)


def _dump(code: str) -> str:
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
    assert _dump("abc") == (
        'Dictionary: [("猫", Interp) = ""]\nContinuation: ""\nMode: Interp\n'
    )


def test_the_whole_state_is_printed_at_exit() -> None:
    """Every non-empty entry, by code point, Interp before Comp, then the mode."""
    # x's entry is "\"\n": the quote and the newline are escaped on its line.
    assert _dump('MyZDNxL"\nDR') == (
        'Dictionary: [("x", Interp) = "\\"\\n"] ("y", Comp) = "Z"\n'
        'Continuation: ""\nMode: Comp\n'
    )


@pytest.mark.parametrize("code", ["N", "NxL", "M"])
def test_removing_from_an_empty_continuation_halts(code: str) -> None:
    with pytest.raises(HaltError):
        run(code, ScriptedIO())


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    examples = [
        (Path(__file__).parents[1] / "combientièm.txt").read_text(),
        "NxNyQLDDx",
        "MyZDNxpyqD",
        "NxabDRcD",
    ]
    corpus = [
        *model.programs(109107, 1500, examples),
        *generated("Combientièm", 1, 60),
    ]
    # Control: a copy whose compiled definition runs R before its string.
    broken = broken_copy(
        model,
        'cont.append("R")\n                cont.extend(reversed(e))',
        'cont.extend(reversed(e))\n                cont.append("R")',
    )
    # A definition can double each step, so the cap is small.
    kinds = match_model("Combientièm", model.run, corpus, 800, control=broken, slack=4)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100
