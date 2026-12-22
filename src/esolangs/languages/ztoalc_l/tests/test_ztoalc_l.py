"""Tests for the ZTOALC L interpreter."""

import pytest

from esolangs.exceptions import HaltError, InputExhaustedError
from esolangs.languages.ztoalc_l.interpreter import _Machine, _prepare_source, run
from esolangs.runtime.io import ScriptedIO


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def _program(start: int, lines: dict[int, str]) -> str:
    """Place ``lines`` by line number; line 1 is the start pointer."""
    return "\n".join(
        [str(start)] + [lines.get(k, "") for k in range(2, max(lines) + 1)]
    )


def test_the_pointer_follows_the_collatz_walk() -> None:
    # 6 -> 3 -> 10 -> 5 -> 16 -> 8 -> 4 -> 2 -> 1, each line once.
    lines = {k: f"print {64 + k}" for k in (6, 3, 10, 5, 16, 8, 4, 2)}
    assert _out(_program(6, lines)) == "FCJEPHDB"


def test_a_missing_or_blank_line_does_nothing() -> None:
    assert _out(_program(8, {4: "", 2: "print 65"})) == "A"
    assert _out("16\nprint 65") == "A"  # 16 -> 8 -> 4 -> 2, line 2 only


def test_a_taken_jump_moves_up_one_line() -> None:
    # Taken: 12 -> 13 -> 40 -> ... -> 1.  Not taken: 12 -> 6 -> 3 -> ... -> 1.
    assert _out(_program(12, {12: "jump if 1", 13: "print 66", 6: "print 65"})) == "B"
    assert _out(_program(12, {12: "jump if 0", 13: "print 66", 6: "print 65"})) == "A"


def test_arithmetic_and_arrays() -> None:
    lines = {
        64: "a = [3]",
        32: "a[2] = 40",
        16: "a[2] += 30",
        8: "a[2] -= 5",
        4: "b = a",
        2: "print b[2]",
    }
    assert _out(_program(64, lines)) == "A"


def test_arrays_are_shared_by_reference() -> None:
    lines = {32: "a = [1]", 16: "b = a", 8: "b[0] = 66", 4: "c = 0", 2: "print a[0]"}
    assert _out(_program(32, lines)) == "B"


def test_nested_arrays() -> None:
    lines = {
        32: "a = [2]",
        16: "a[1] = [3]",
        8: "a[1][2] = 67",
        4: "c = 0",
        2: "print a[1][2]",
    }
    assert _out(_program(32, lines)) == "C"


def test_a_new_array_reads_zero() -> None:
    assert _out(_program(8, {8: "a = [4]", 4: "a[0] += 65", 2: "print a[3]"})) == "\0"


def test_input_reads_a_character_code() -> None:
    assert _out(_program(4, {4: "x = input", 2: "print x"}), "Q") == "Q"


def test_every_input_a_line_names_is_read_in_order() -> None:
    lines = {8: "a = [100]", 4: "a[input] = input", 2: "print a[49]"}
    assert _out(_program(8, lines), "1Z") == "Z"


def test_an_add_reads_its_subscripts_once() -> None:
    lines = {16: "a = [100]", 8: "a[input] += 66", 4: "x = input", 2: "print x"}
    assert _out(_program(16, lines), "1C") == "C"


@pytest.mark.parametrize(
    ("code", "stdin", "error"),
    [
        ("2\nprint x", "", HaltError),
        ("2\nprint 128", "", HaltError),
        ("2\nprint -1", "", HaltError),
        ("4\nprint a[2]\n\na = [2]", "", HaltError),
        ("4\nprint a[0]\n\na = 5", "", HaltError),
        ("4\nprint a\n\na = [2]", "", HaltError),
        ("2\nx = [-1]", "", HaltError),
        ("2\nx = input", "", InputExhaustedError),
    ],
)
def test_invalid_operations_halt(code: str, stdin: str, error: type) -> None:
    with pytest.raises(error):
        _out(code, stdin)


@pytest.mark.parametrize(
    "code",
    [
        "",
        "x",
        "-3\n",
        "0\n",
        "2\njump 0 1",
        "2\njump if",
        "2\nprint",
        "2\nfoo bar",
        "2\nx = a[",
        "2\nx = a[]",
        "2\nx = a]1",
        "2\n[3] = 1",
        "2\n5 = 1",
        "2\nx == 1",
    ],
)
def test_malformed_programs_are_rejected(code: str) -> None:
    with pytest.raises(ValueError, match=r"line|ends|empty|missing|after|name"):
        _prepare_source(code)


def test_the_machine_steps_and_halts_at_line_one() -> None:
    machine = _Machine(_prepare_source("4\nprint 65\n\nx = 1"), ScriptedIO())
    seen = []
    while not machine.halted:
        seen.append(machine.ip)
        machine.step()
    assert seen == [4, 2]
    assert machine.variables == {"x": 1}
