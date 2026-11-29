"""Tests for the pd.NA interpreter, from the page (rev. 147169)."""

import pytest

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.pd_na.interpreter import run
from esolangs.runtime.io import ScriptedIO

#: The page's try/catch example, its three comments replaced by prints.
_EXAMPLE = '{( "Cell is nonzero" | "Cell is zero") | "Cell is NA"}'


def _output(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


@pytest.mark.parametrize(
    ("setup", "out"), [(":05", "nonzero"), (":", "zero"), ("?", "NA")]
)
def test_the_page_try_catch_example(setup: str, out: str) -> None:
    code = _EXAMPLE.replace('"Cell is nonzero"', ">:6e.:6f.:6e.<")
    code = code.replace('"Cell is zero"', ">:7a.<").replace('"Cell is NA"', ">:4e.<")
    assert _output(setup + code) == {"nonzero": "non", "zero": "z", "NA": "N"}[out]


def test_the_page_example_parses_with_comments() -> None:
    assert _output(_EXAMPLE) == ""


def test_eof_reads_na_which_the_catch_sees() -> None:
    assert _output(",{(:31.|:30.)|:4e.}") == "N"
    assert _output(",{(:31.|:30.)|:4e.}", "\0") == "0"


@pytest.mark.parametrize(
    ("code", "out"),
    [
        (":41.", "A"),
        ("+41.", "A"),
        ("+.-.", "\x01\x00"),
        (":ff+.", "\x00"),
        (":4.", "\x00"),  # one digit is no argument: ":" then a comment "4"
        (":4A.", "\x00"),  # uppercase is not hex
        ("+41&+.", "B"),
        (":07^:03^_+30.", "4"),
        (":07^:03^/+30.", "2"),
        (":07^:03^%+30.", "1"),
        (":07^:03^*+30.", "E"),
        (":03[>+.<-]", "\x01\x02\x03"),
        (":03[>+.<-#]>+30.", "\x011"),
        ("<+41.>.", "A\x00"),
    ],
)
def test_commands(code: str, out: str) -> None:
    assert _output(code) == out


def test_na_propagates_through_arithmetic() -> None:
    assert _output("?+{(|)|:4e.}") == "N"
    assert _output("?^:01^={(|)|:4e.}") == "N"
    assert _output(":01^:^/{(|)|:4e.}") == "N"


def test_testing_na_outside_a_try_halts() -> None:
    with pytest.raises(HaltError):
        run("?()", ScriptedIO())


def test_output_before_an_error_is_written() -> None:
    io = ScriptedIO()
    with pytest.raises(HaltError):
        run(":41.?.", io)
    assert io.getvalue() == "A"


def test_break_out_of_a_try_closes_it() -> None:
    # The break leaves the try block, so a later NA test is uncaught.
    with pytest.raises(HaltError):
        run("+[{#|}]?()", ScriptedIO())


@pytest.mark.parametrize(
    "code", ["[", "]", "(|", "(||)", "{}", "{{|}|}", "#", "[|]", '"', "{(})"]
)
def test_malformed_programs(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())
